# ChatTodo 0.2.0

用于项目规划与 Todo 审核流程的 **Python 领域库**。0.2.0 保留 0.1.0 的有序任务树和原子变更，并增加 TodoStore 的来源、审核、澄清、确认、路由和执行回执。

<div class="grid cards" markdown>

- **Python 接入**

    从 [Python 接口树](interface-tree.md) 开始创建画布、修改节点和保存视图。

- **数据边界**

    [能力地图](capability-map.md) 说明节点、版本、owner、幂等和撤销。

- **真实命令**

    [CLI 树](cli-tree.md) 列出已注册的根选项。业务操作通过 Python API 使用。

- **完整网页**

    [ChatSite Todo](https://arch.gh.wzhecnu.cn/ChatSite/todo-workbench/) 提供登录、多画布、Markdown 与模型协作。

</div>

## 安装

```bash
pip install "ChatTodo>=0.2.0,<0.3.0"
chattodo --version
chattodo --tree
```

| 目标 | 接口 |
|---|---|
| 只写标题构思 | 节点 `body` 留空 |
| 后端管理任务 | `BoardStore` |
| Todo 来源与审核 | `TodoStore` |
| 预览或校验变更 | `validate_nodes` / `apply_operations` |
| 浏览器与模型协作 | 安装 `ChatSite[todo]` |

ChatTodo 不负责登录、HTTP、模型调用或外部任务执行。它不会把讨论结果自动标记为已实施。ChatBili bridge、ChatSite 网站和生产调度仍属于适配层。
