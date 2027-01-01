# CLI 能力地图

```text
chattodo
├── --help
├── --version
├── --tree
├── --tree-brief
├── init
├── ingest
├── list
├── score
├── clarify
├── answer
├── confirm
├── route-existing
├── route-autotask
├── claim
├── finish
└── tree-summary
```

业务命令操作本地 TodoStore。来源输入先进入 review，澄清和用户确认保留
在状态流中，`claim` 只领取显式排期的 agent 任务。公共 CLI 不读取网站会话，
不自动执行模型输出，也不安装或修改调度。

运行真实 CLI 树是开发和发布门禁之一。文档必须和 CLI 的实际输出同步。
