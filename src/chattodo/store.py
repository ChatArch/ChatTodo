"""Public local Todo domain store.

The package stores canonical Todo state and events locally. Website adapters,
model providers, browser identity and schedulers remain integration boundaries.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


ORIGINS = {"voice", "note", "tree", "chatbili_feedback", "manual"}
REVIEW_STATES = {"review", "needs_clarification", "accepted", "trash_suggested", "trash"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stable_id(owner: str, origin: str, source_id: str) -> str:
    return f"{origin}/{hashlib.sha256(f'{owner}|{source_id}'.encode()).hexdigest()}"


class TodoStore:
    def __init__(self, path: Path, owner: str = "todo-owner") -> None:
        self.path = Path(path)
        self.owner = owner
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS todos(
              id TEXT PRIMARY KEY, owner TEXT NOT NULL, origin TEXT NOT NULL,
              source_id TEXT NOT NULL, source_ref TEXT NOT NULL DEFAULT '',
              raw_text TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL,
              score REAL NOT NULL DEFAULT 0, score_reason TEXT NOT NULL DEFAULT '',
              state TEXT NOT NULL, attention TEXT NOT NULL DEFAULT 'normal',
              due TEXT NOT NULL DEFAULT '', project_id TEXT NOT NULL DEFAULT '',
              thread_id TEXT NOT NULL DEFAULT '', route TEXT NOT NULL DEFAULT '',
              result TEXT NOT NULL DEFAULT '', trash_reason TEXT NOT NULL DEFAULT '',
              pseudo_node INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 1,
              created TEXT NOT NULL, changed TEXT NOT NULL,
              UNIQUE(owner,origin,source_id)
            );
            CREATE TABLE IF NOT EXISTS events(
              id INTEGER PRIMARY KEY AUTOINCREMENT, todo_id TEXT NOT NULL,
              kind TEXT NOT NULL, actor TEXT NOT NULL, payload TEXT NOT NULL,
              created TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS conversations(
              id TEXT PRIMARY KEY, todo_id TEXT NOT NULL, kind TEXT NOT NULL,
              question TEXT NOT NULL, options TEXT NOT NULL, answer TEXT NOT NULL DEFAULT '',
              state TEXT NOT NULL, created TEXT NOT NULL, changed TEXT NOT NULL
            );
            """
        )
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    def _todo(self, todo_id: str) -> sqlite3.Row:
        row = self.db.execute("SELECT * FROM todos WHERE id=? AND owner=?", (todo_id, self.owner)).fetchone()
        if row is None:
            raise KeyError(todo_id)
        return row

    def _event(self, todo_id: str, kind: str, actor: str, payload: dict) -> None:
        self.db.execute(
            "INSERT INTO events(todo_id,kind,actor,payload,created) VALUES(?,?,?,?,?)",
            (todo_id, kind, actor, json.dumps(payload, ensure_ascii=False, sort_keys=True), now_iso()),
        )

    def _update(self, todo_id: str, **fields) -> sqlite3.Row:
        fields["changed"] = now_iso()
        fields["version"] = self._todo(todo_id)["version"] + 1
        names = ",".join(f"{key}=?" for key in fields)
        self.db.execute(f"UPDATE todos SET {names} WHERE id=? AND owner=?", (*fields.values(), todo_id, self.owner))
        self.db.commit()
        return self._todo(todo_id)

    def ingest(self, *, origin: str, source_id: str, title: str, detail: str,
               raw_text: str = "", source_ref: str = "", pseudo_node: bool = False) -> dict:
        if origin not in ORIGINS:
            raise ValueError("unknown origin")
        if not source_id or not title or not detail:
            raise ValueError("source_id, title and detail are required")
        todo_id = stable_id(self.owner, origin, source_id)
        old = self.db.execute("SELECT * FROM todos WHERE id=?", (todo_id,)).fetchone()
        if old is not None:
            return {**dict(old), "deduplicated": True}
        stamp = now_iso()
        self.db.execute(
            """INSERT INTO todos
              (id,owner,origin,source_id,source_ref,raw_text,title,detail,state,pseudo_node,created,changed)
              VALUES(?,?,?,?,?,?,?,?,'review',?,?,?)""",
            (todo_id, self.owner, origin, source_id, source_ref, raw_text, title, detail, int(pseudo_node), stamp, stamp),
        )
        self._event(todo_id, "ingested", "source", {"origin": origin, "source_id": source_id, "pseudo_node": pseudo_node})
        self.db.commit()
        return {**dict(self._todo(todo_id)), "deduplicated": False}

    def list(self) -> list[dict]:
        return [dict(row) for row in self.db.execute("SELECT * FROM todos WHERE owner=? ORDER BY created", (self.owner,))]

    def run_cycle(self, sources: list[dict]) -> dict:
        """Process source proposals in one bounded review cycle.

        The cycle may score, suggest Trash or open clarification. It never
        confirms, schedules or claims a Todo without an explicit owner action.
        """
        processed = []
        for item in sources:
            row = self.ingest(
                origin=item["origin"], source_id=item["source_id"], title=item["title"],
                detail=item["detail"], raw_text=item.get("raw_text", ""),
                source_ref=item.get("source_ref", ""), pseudo_node=bool(item.get("pseudo_node", False)),
            )
            if "score" in item:
                row = self.score(row["id"], item["score"], item.get("score_reason", "model review"))
            if item.get("clarification"):
                row = self.clarify(row["id"], item["clarification"], item.get("options", []))
            elif item.get("trash_reason"):
                row = self.suggest_trash(row["id"], item["trash_reason"])
            processed.append(row)
        return {"items": processed, "claim": self.claim_due()}

    def score(self, todo_id: str, value: float, reason: str, actor: str = "model") -> dict:
        if not 0 <= value <= 1:
            raise ValueError("score must be between 0 and 1")
        row = self._todo(todo_id)
        if row["state"] in {"trash", "merged", "done"}:
            raise ValueError("cannot score terminal todo")
        row = self._update(todo_id, score=value, score_reason=reason)
        self._event(todo_id, "scored", actor, {"score": value, "reason": reason})
        self.db.commit()
        return dict(row)

    def suggest_trash(self, todo_id: str, reason: str, actor: str = "model") -> dict:
        row = self._todo(todo_id)
        if row["state"] not in REVIEW_STATES:
            raise ValueError("trash suggestion requires a reviewable todo")
        row = self._update(todo_id, state="trash_suggested", attention="trash", trash_reason=reason)
        self._event(todo_id, "trash_suggested", actor, {"reason": reason})
        self.db.commit()
        return dict(row)

    def confirm_trash(self, todo_id: str, actor: str) -> dict:
        self._require_owner(actor)
        row = self._todo(todo_id)
        if row["state"] != "trash_suggested":
            raise ValueError("only a suggested item can enter trash")
        row = self._update(todo_id, state="trash", attention="trash")
        self._event(todo_id, "trash_confirmed", actor, {})
        self.db.commit()
        return dict(row)

    def restore(self, todo_id: str, actor: str) -> dict:
        self._require_owner(actor)
        row = self._todo(todo_id)
        if row["state"] != "trash":
            raise ValueError("todo is not in trash")
        row = self._update(todo_id, state="review", attention="normal")
        self._event(todo_id, "restored", actor, {})
        self.db.commit()
        return dict(row)

    def clarify(self, todo_id: str, question: str, options: list[str], actor: str = "model") -> dict:
        row = self._todo(todo_id)
        if row["state"] not in {"review", "trash_suggested"} or not question or len(options) < 2:
            raise ValueError("clarification requires a reviewable todo and two options")
        conversation_id = "clarify/" + hashlib.sha256(f"{todo_id}|{question}".encode()).hexdigest()[:32]
        stamp = now_iso()
        self.db.execute(
            "INSERT OR REPLACE INTO conversations(id,todo_id,kind,question,options,state,created,changed) VALUES(?,?,?,?,?,?,?,?)",
            (conversation_id, todo_id, "clarification", question, json.dumps(options, ensure_ascii=False), "open", stamp, stamp),
        )
        row = self._update(todo_id, state="needs_clarification")
        self._event(todo_id, "clarification_opened", actor, {"conversation_id": conversation_id, "question": question, "options": options})
        self.db.commit()
        return {**dict(row), "conversation_id": conversation_id, "options": options}

    def answer(self, todo_id: str, option: str, actor: str) -> dict:
        self._require_owner(actor)
        row = self._todo(todo_id)
        conversation = self.db.execute(
            "SELECT * FROM conversations WHERE todo_id=? AND state='open' ORDER BY created DESC LIMIT 1", (todo_id,)
        ).fetchone()
        if row["state"] != "needs_clarification" or conversation is None:
            raise ValueError("no open clarification")
        options = json.loads(conversation["options"])
        if option not in options:
            raise ValueError("option is not available")
        stamp = now_iso()
        self.db.execute("UPDATE conversations SET answer=?,state='answered',changed=? WHERE id=?", (option, stamp, conversation["id"]))
        row = self._update(todo_id, state="review")
        self._event(todo_id, "clarification_answered", actor, {"conversation_id": conversation["id"], "answer": option})
        self.db.commit()
        return dict(row)

    def confirm(self, todo_id: str, actor: str) -> dict:
        self._require_owner(actor)
        row = self._todo(todo_id)
        if row["state"] not in {"review", "needs_clarification", "accepted"}:
            raise ValueError("todo is not confirmable")
        if row["state"] == "needs_clarification":
            raise ValueError("answer clarification first")
        row = self._update(todo_id, state="accepted")
        self._event(todo_id, "confirmed", actor, {})
        self.db.commit()
        return dict(row)

    def route_existing(self, todo_id: str, project_id: str, thread_id: str, actor: str) -> dict:
        self._require_owner(actor)
        row = self._todo(todo_id)
        if row["state"] != "accepted" or not project_id or not thread_id:
            raise ValueError("existing route requires confirmed todo, project and thread")
        row = self._update(todo_id, state="agent", project_id=project_id, thread_id=thread_id, route="existing", due=now_iso())
        self._event(todo_id, "scheduled_existing", actor, {"project_id": project_id, "thread_id": thread_id})
        self.db.commit()
        return dict(row)

    def route_new_autotask(self, todo_id: str, project_id: str, actor: str) -> dict:
        self._require_owner(actor)
        row = self._todo(todo_id)
        if row["state"] != "accepted" or not project_id:
            raise ValueError("new AutoTask route requires confirmed todo and project")
        thread_id = "autotask/" + hashlib.sha256(f"{todo_id}|{project_id}".encode()).hexdigest()[:32]
        row = self._update(todo_id, state="agent", project_id=project_id, thread_id=thread_id, route="new_autotask", due=now_iso())
        self._event(todo_id, "scheduled_new_autotask", actor, {"project_id": project_id, "thread_id": thread_id})
        self.db.commit()
        return dict(row)

    def claim_due(self) -> dict | None:
        row = self.db.execute("SELECT * FROM todos WHERE owner=? AND state='agent' AND due<=? ORDER BY due,created LIMIT 1", (self.owner, now_iso())).fetchone()
        if row is None:
            return None
        updated = self._update(row["id"], state="running")
        self._event(row["id"], "claimed", "worker", {})
        self.db.commit()
        return dict(updated)

    def finish(self, todo_id: str, state: str, result: str) -> dict:
        if state not in {"done", "blocked", "failed"}:
            raise ValueError("invalid finish state")
        row = self._todo(todo_id)
        if row["state"] != "running":
            raise ValueError("todo is not running")
        row = self._update(todo_id, state=state, result=result)
        self._event(todo_id, "finished", "worker", {"state": state, "result": result})
        self.db.commit()
        return dict(row)

    def merge(self, primary_id: str, duplicate_id: str, actor: str) -> dict:
        self._require_owner(actor)
        primary = self._todo(primary_id)
        duplicate = self._todo(duplicate_id)
        if primary_id == duplicate_id or duplicate["state"] in {"running", "done"}:
            raise ValueError("cannot merge this todo")
        updated = self._update(duplicate_id, state="merged", attention="merged", trash_reason=f"merged into {primary_id}")
        self._event(primary_id, "merged", actor, {"duplicate_id": duplicate_id})
        self._event(duplicate_id, "merged_into", actor, {"primary_id": primary_id})
        self.db.commit()
        return dict(updated)

    def tree_summary(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT id,origin,project_id,thread_id,state,title,result FROM todos WHERE owner=? AND state IN ('done','blocked','failed') ORDER BY changed",
            (self.owner,),
        )
        return [dict(row) for row in rows]

    def _require_owner(self, actor: str) -> None:
        if actor != self.owner:
            raise PermissionError("only Todo owner may confirm or execute")

