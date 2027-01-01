# ChatTodo

ChatTodo 0.2.0 provides ordered task forests plus canonical Todo review, clarification, confirmation, routing and execution receipt APIs.

Install with `pip install "ChatTodo>=0.2.0,<0.3.0"`.

Documentation: https://arch.gh.wzhecnu.cn/ChatTodo/en/

For the complete Web workbench, install `ChatSite[todo]`. ChatTodo is a domain library, not a Web server.

```python
from chatenv import get_paths
from chattodo.board import BoardStore

store = BoardStore(get_paths().home_dir / "chattodo" / "boards.sqlite3")
board = store.create("example-user", title="Project plan")
root = board["nodes"][0]["id"]
result = store.mutate(
    board["id"], "example-user", board["revision"], "first-task-request",
    [{"op": "create", "node": {
        "id": "first-task", "parent_id": root, "title": "Define the scope",
        "body": "## Goal\nAgree on the deliverable.",
    }}],
)
print(result["change"]["counts"])
```

`validate_nodes` and `apply_operations` are non-mutating pure functions. `BoardStore` exposes `create`, `list`, `get`, `mutate`, `undo`, `save_view`, `history`, and `delete`. Semantic revisions are independent from view state. Requests are bound to their idempotency keys; owner boundaries and private storage permissions are enforced.

`TodoStore` exposes source ingestion, scoring, reversible Trash suggestions, clarification, owner confirmation, existing-thread and AutoTask routing, worker receipts, merge records and Tree summaries. It keeps source and raw text metadata and never turns model output into execution authorization.

Web pages, authentication, same-origin HTTP APIs, model providers, ChatBili bridge, AutoTask desktop and schedulers belong to adapters. The public package does not start a Web server or create credentials.

Run `python -m pytest -q`, `chattodo --version`, `chattodo --tree`, `chattodo --tree-brief`, and `python -m build` for source validation.
