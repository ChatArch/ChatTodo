"""Command line interface for the public ChatTodo domain store."""

from __future__ import annotations

import json
from pathlib import Path

import click
from chatstyle import add_tree_option

from chattodo import TodoStore, __version__


def default_db() -> Path:
    return Path.home() / ".chatarch" / "chattodo" / "tasks.sqlite3"


def open_store(db: Path, owner: str) -> TodoStore:
    return TodoStore(db.expanduser(), owner=owner)


def emit(value) -> None:
    click.echo(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


@click.group(name="chattodo", invoke_without_command=True, no_args_is_help=True)
@click.version_option(__version__, prog_name="chattodo")
@add_tree_option(renderer_options={"root_name": "chattodo"})
def main() -> None:
    """Manage local canonical Todo state and review events."""


@main.command()
@click.option("--db", type=click.Path(path_type=Path), default=default_db, show_default=True)
@click.option("--owner", default="todo-owner", show_default=True)
def init(db: Path, owner: str) -> None:
    """Create or open a local Todo store."""
    store = open_store(db, owner)
    store.close()
    click.echo(str(db.expanduser()))


@main.command()
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
@click.option("--origin", type=click.Choice(["voice", "note", "tree", "chatbili_feedback", "manual"]), required=True)
@click.option("--source-id", required=True)
@click.option("--title", required=True)
@click.option("--detail", required=True)
@click.option("--raw-text", default="")
@click.option("--source-ref", default="")
@click.option("--pseudo-node", is_flag=True)
def ingest(db: Path, owner: str, origin: str, source_id: str, title: str, detail: str,
           raw_text: str, source_ref: str, pseudo_node: bool) -> None:
    """Ingest one source proposal into review state."""
    store = open_store(db, owner)
    try:
        emit(store.ingest(origin=origin, source_id=source_id, title=title, detail=detail,
                          raw_text=raw_text, source_ref=source_ref, pseudo_node=pseudo_node))
    finally:
        store.close()


@main.command(name="list")
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def list_todos(db: Path, owner: str) -> None:
    """List local Todo records."""
    store = open_store(db, owner)
    try:
        emit(store.list())
    finally:
        store.close()


@main.command()
@click.argument("todo_id")
@click.option("--score", type=click.FloatRange(0, 1), required=True)
@click.option("--reason", required=True)
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def score(todo_id: str, score: float, reason: str, db: Path, owner: str) -> None:
    """Record an assistive importance score."""
    store = open_store(db, owner)
    try:
        emit(store.score(todo_id, score, reason))
    finally:
        store.close()


@main.command()
@click.argument("todo_id")
@click.option("--question", required=True)
@click.option("--option", "options", multiple=True, required=True)
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def clarify(todo_id: str, question: str, options: tuple[str, ...], db: Path, owner: str) -> None:
    """Open a clarification conversation."""
    store = open_store(db, owner)
    try:
        emit(store.clarify(todo_id, question, list(options)))
    finally:
        store.close()


@main.command()
@click.argument("todo_id")
@click.option("--option", "answer", required=True)
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def answer(todo_id: str, answer: str, db: Path, owner: str) -> None:
    """Answer an open clarification."""
    store = open_store(db, owner)
    try:
        emit(store.answer(todo_id, answer, owner))
    finally:
        store.close()


@main.command()
@click.argument("todo_id")
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def confirm(todo_id: str, db: Path, owner: str) -> None:
    """Confirm a reviewable Todo for further routing."""
    store = open_store(db, owner)
    try:
        emit(store.confirm(todo_id, owner))
    finally:
        store.close()


@main.command(name="route-existing")
@click.argument("todo_id")
@click.option("--project-id", required=True)
@click.option("--thread-id", required=True)
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def route_existing(todo_id: str, project_id: str, thread_id: str, db: Path, owner: str) -> None:
    """Route a confirmed Todo to an existing project and thread."""
    store = open_store(db, owner)
    try:
        emit(store.route_existing(todo_id, project_id, thread_id, owner))
    finally:
        store.close()


@main.command(name="route-autotask")
@click.argument("todo_id")
@click.option("--project-id", required=True)
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def route_autotask(todo_id: str, project_id: str, db: Path, owner: str) -> None:
    """Create a stable new AutoTask route for a confirmed Todo."""
    store = open_store(db, owner)
    try:
        emit(store.route_new_autotask(todo_id, project_id, owner))
    finally:
        store.close()


@main.command()
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def claim(db: Path, owner: str) -> None:
    """Claim one due, explicitly scheduled Todo."""
    store = open_store(db, owner)
    try:
        emit(store.claim_due())
    finally:
        store.close()


@main.command()
@click.argument("todo_id")
@click.option("--state", type=click.Choice(["done", "blocked", "failed"]), required=True)
@click.option("--result", required=True)
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def finish(todo_id: str, state: str, result: str, db: Path, owner: str) -> None:
    """Write an execution receipt."""
    store = open_store(db, owner)
    try:
        emit(store.finish(todo_id, state, result))
    finally:
        store.close()


@main.command(name="tree-summary")
@click.option("--db", type=click.Path(path_type=Path), default=default_db)
@click.option("--owner", default="todo-owner", show_default=True)
def tree_summary(db: Path, owner: str) -> None:
    """Read verified execution results for a Tree projection."""
    store = open_store(db, owner)
    try:
        emit(store.tree_summary())
    finally:
        store.close()


if __name__ == "__main__":
    main()
