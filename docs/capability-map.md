# 能力地图

ChatTodo 0.2.0 是领域包。它提供本地状态、验证、审核路由和回执 API，接入方负责登录、模型、网站和调度。

| 能力 | 状态 | 说明 |
| --- | --- | --- |
| 有序任务森林 | 已实现 | `BoardStore`、`validate_nodes` 和 `apply_operations` 支持父子关系、排序、原子操作、版本和撤销。 |
| BoardStore 持久化 | 已实现 | owner 隔离、SQLite 私有路径、request_id 幂等、history、undo 和 view_revision。 |
| canonical Todo 流程 | 已实现 | `TodoStore` 支持 voice、note、tree、ChatBili feedback 和 manual 来源，review、澄清、确认、排期、claim、finish 和 Tree 汇总。 |
| 注意力筛选 | 已实现 | `TodoStore.score` 记录辅助评分，`suggest_trash`、`confirm_trash` 和 `restore` 保留用户确认与恢复边界。 |
| 已有节点与 AutoTask 路由 | 已实现 | `route_existing` 保存 project/thread，`route_new_autotask` 生成稳定线程标识。两者都需要 Todo owner 先确认。 |
| CLI | 已实现 | `init`、`ingest`、`list`、`score`、`clarify`、`answer`、`confirm`、路由、`claim`、`finish` 和 `tree-summary`。 |
| 网站和模型适配 | 适配层 | ChatLogin、ChatTodo 网站、ChatBili bridge、模型调用和生产调度不在公共包内。 |

## 安全边界

- TodoStore 只接受调用方传入的 owner 字符串。它不是登录系统。
- review、澄清和 Trash proposal 不会自动变成执行授权。
- `confirm`、路由、Trash 确认和恢复要求同一 Todo owner。
- 模型输出、网站反馈和其他用户输入不能直接调用 worker。
- 公共包不读取凭据，不启动网络连接，不创建定时任务，不上传数据。

## 版本边界

PyPI 和远端 main 已有 ChatTodo 0.1.0 task-forest 版本。0.2.0 在兼容 BoardStore 的基础上增加 TodoStore 领域 API。私有网站适配和运行部署保持单独版本与回滚记录。
