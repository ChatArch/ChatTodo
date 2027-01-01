# Python 接口树

## BoardStore

```text
chattodo.board
├── BoardError
├── validate_nodes
├── apply_operations
└── BoardStore
    ├── create / list / get
    ├── mutate / undo / history
    ├── save_view
    └── delete
```

## TodoStore

```text
chattodo.store
└── TodoStore
    ├── ingest / list / run_cycle
    ├── score / suggest_trash / confirm_trash / restore
    ├── clarify / answer / confirm
    ├── route_existing / route_new_autotask
    ├── claim_due / finish
    ├── merge
    └── tree_summary
```

`TodoStore` stores canonical local Todo state and events. It records source,
raw text, project, thread, route, result and version. It does not authenticate
users or call a model, website, scheduler or Codex desktop.

## Release checks

Every public interface has isolated tests. The release candidate must also run
the real installed `chattodo --version`, `--tree`, `--tree-brief`, package build,
`twine check`, strict MkDocs build and a clean-install smoke test.
