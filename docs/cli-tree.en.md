# CLI Tree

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

Business commands operate on the local `TodoStore`. Source proposals begin in
review state. Clarification and owner confirmation stay explicit. `claim`
only takes explicitly scheduled agent work. The public CLI does not start a
Web service or install a scheduler.
