import pytest

from chattodo.board import BoardError, BoardStore, apply_operations, validate_nodes


def test_board_store_owner_revision_idempotency_and_undo(tmp_path):
    store = BoardStore(tmp_path / "boards.sqlite3")
    board = store.create("alice", title="Plan")
    root = board["nodes"][0]["id"]
    result = store.mutate(
        board["id"], "alice", 0, "request-1",
        [{"op": "create", "node": {"id": "task-1", "parent_id": root, "title": "Task"}}],
    )
    assert result["change"]["counts"]["created"] == 1
    replay = store.mutate(
        board["id"], "alice", 0, "request-1",
        [{"op": "create", "node": {"id": "task-1", "parent_id": root, "title": "Task"}}],
    )
    assert replay == result
    with pytest.raises(BoardError) as conflict:
        store.mutate(board["id"], "alice", 0, "request-2", [])
    assert conflict.value.code == "revision_conflict"
    with pytest.raises(BoardError) as hidden:
        store.get(board["id"], "bob")
    assert hidden.value.code == "not_found"
    current = store.get(board["id"], "alice")
    undone = store.undo(board["id"], "alice", current["revision"], "undo-1")
    assert not any(node["id"] == "task-1" for node in undone["board"]["nodes"])


def test_pure_validation_rejects_cycles_and_delete_confirmation():
    with pytest.raises(BoardError):
        validate_nodes([{"id": "a", "parent_id": "b", "title": "A"}, {"id": "b", "parent_id": "a", "title": "B"}])
    nodes = [{"id": "root", "title": "Root"}, {"id": "child", "parent_id": "root", "title": "Child"}]
    with pytest.raises(BoardError) as required:
        apply_operations(nodes, [{"op": "delete", "id": "root"}])
    assert required.value.code == "confirmation_required"
