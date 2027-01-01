from chattodo.store import TodoStore


def test_sources_review_clarification_routes_and_receipts(tmp_path):
    store = TodoStore(tmp_path / "tasks.sqlite3")
    try:
        voice = store.ingest(
            origin="voice", source_id="meeting-1", title="修复入口", detail="修复手机历史入口",
            raw_text="Voice 原文", source_ref="voice://meeting-1",
        )
        assert voice["state"] == "review"
        assert store.ingest(origin="voice", source_id="meeting-1", title="重复", detail="重复")["deduplicated"]

        note = store.ingest(
            origin="note", source_id="note-1", title="整理方向", detail="确定阅读范围",
            raw_text="随记原文", source_ref="note://note-1",
        )
        tree = store.ingest(
            origin="tree", source_id="tree-1", title="接续项目", detail="Tree 伪节点",
            source_ref="tree://tree-1", pseudo_node=True,
        )
        assert tree["pseudo_node"] == 1
        store.clarify(voice["id"], "先修什么？", ["入口", "测试"])
        try:
            store.confirm(voice["id"], "todo-owner")
        except ValueError:
            pass
        else:
            raise AssertionError("clarification must block confirmation")
        store.answer(voice["id"], "入口", "todo-owner")
        store.confirm(voice["id"], "todo-owner")
        store.route_existing(voice["id"], "project-1", "thread-1", "todo-owner")
        claimed = store.claim_due()
        assert claimed and claimed["state"] == "running"
        store.finish(voice["id"], "done", "已完成")

        store.confirm(tree["id"], "todo-owner")
        routed = store.route_new_autotask(tree["id"], "project-2", "todo-owner")
        assert routed["route"] == "new_autotask"
        store.claim_due()
        store.finish(tree["id"], "blocked", "等待范围确认")
        assert {row["id"] for row in store.tree_summary()} == {voice["id"], tree["id"]}

        store.score(note["id"], 0.2, "关联较弱")
        store.suggest_trash(note["id"], "用户可能不想继续")
        store.confirm_trash(note["id"], "todo-owner")
        assert store.restore(note["id"], "todo-owner")["state"] == "review"
    finally:
        store.close()


def test_other_actor_cannot_confirm_or_route(tmp_path):
    store = TodoStore(tmp_path / "tasks.sqlite3")
    try:
        row = store.ingest(origin="manual", source_id="m1", title="待确认", detail="内容")
        for action in (
            lambda: store.confirm(row["id"], "other-user"),
            lambda: store.confirm_trash(row["id"], "other-user"),
        ):
            try:
                action()
            except PermissionError:
                pass
            else:
                raise AssertionError("foreign actor must not authorize a Todo")
    finally:
        store.close()
