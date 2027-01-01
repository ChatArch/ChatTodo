# Capability Map

| Capability | Status | Boundary |
| --- | --- | --- |
| Ordered task forests | Implemented | `BoardStore`, structural validation, atomic operations and undo. |
| BoardStore persistence | Implemented | Owner isolation, SQLite private paths, revisions and request idempotency. |
| Canonical Todo flow | Implemented | `TodoStore` supports voice, note, tree, ChatBili feedback and manual sources, review, clarification, confirmation, routing and receipts. |
| Attention support | Implemented | Scores and reversible Trash suggestions keep user confirmation in the loop. |
| Existing thread and AutoTask routing | Implemented | Routing requires an owner-confirmed Todo and stores project/thread references. |
| CLI | Implemented | Local initialization, ingestion, review, routing, claim, finish and Tree summary commands. |
| Web, models and production adapters | Adapter boundary | ChatSite, ChatBili, model providers, Codex Desktop and schedulers are separate. |

The public package does not authenticate users, call websites, read credentials,
start a scheduler or execute model output automatically.
