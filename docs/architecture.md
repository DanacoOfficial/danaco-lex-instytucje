# Danaco LEX Institutions: Architecture overview

The diagram shows the main parts of the product and the direction of requests. It omits hosts, addresses and implementation details.

```mermaid
flowchart LR
    U([User])
    C0["Collectors<br/><small>public registers</small>"]
    C1["Assembly<br/><small>merge, deduplicate, classify</small>"]
    C2["Update<br/><small>quarterly run, test gate, rollback</small>"]
    C3["Service<br/><small>search and API</small>"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

| Part | Role |
|---|---|
| Collectors | public registers |
| Assembly | merge, deduplicate, classify |
| Update | quarterly run, test gate, rollback |
| Service | search and API |
