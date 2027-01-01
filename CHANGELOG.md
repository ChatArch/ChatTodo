# 更新记录

## 0.2.0 — 待发布

- 保留 0.1.0 的 `BoardStore` 任务树、原子变更、版本校验、请求幂等、撤销和视图接口。
- 新增 `TodoStore`，支持 voice、note、tree、ChatBili feedback 和 manual 来源。
- 新增 review、澄清、用户确认、评分、可恢复 Trash、已有线程续接、新 AutoTask 路由、claim/finish 回执、合并和 Tree 汇总。
- 明确公共包边界。网站、登录、模型、ChatBili bridge、AutoTask 桌面和生产调度属于适配层。
- 增加 TodoStore 单元测试和 CLI 树测试。发布前仍需完成严格文档、构建、clean install、PyPI 和私有适配层独立验收。

## 0.1.0 — 2026-09-09

- 提供有序任务森林、结构验证与原子 create/update/move/delete 操作。
- 新增 SQLite BoardStore、owner 隔离、语义版本、请求幂等、变更历史与撤销。
- 视图单独保存并支持 view_revision 并发保护。
- 标题优先，Markdown 正文可留空；限制节点数、层级、操作批次和正文大小。
- 补齐领域接口、CLI 真实边界与中英文使用文档。

## 0.0.1 — 2026-09-08

- 初始化 Python 包和标准 CLI 选项。
