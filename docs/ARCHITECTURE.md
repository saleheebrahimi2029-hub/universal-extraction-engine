# Public UIEE architecture

## Repository layout

| Path | Role |
|---|---|
| `src/uiee/` | Python SDK and CLI for source plans, evidence checks and draft archives |
| `skills/uiee/` | Portable host instructions and ten construction profiles |
| `examples/` | Synthetic source and executable SDK walkthrough |
| `tests/` | Contract, denial, integrity and ten-category regression cases |
| `downloads/` | Installable public Wheel, source archive, portable skill and checksums |
| `.github/workflows/` | Installed-Wheel and CLI verification matrix |

## Data flow

```mermaid
flowchart TD
    A["Authorized files"] --> B["Source plan and search"]
    B --> C["Host proposals"]
    C --> D["Evidence review"]
    D --> E{"Required evidence usable?"}
    E -->|Yes| F["Construction request"]
    E -->|Incomplete or conflicting| G["Human review"]
    F --> H["Host-authored draft files"]
    H --> I["Structure and digest checks"]
    I --> J["Review-only ZIP"]
```

The host interprets meaning and proposes findings. The SDK binds findings to exact Unicode spans and source hashes. It checks required fields, detects conflicting quotes, validates the artifact structure and writes a deterministic draft archive. Reviewers establish semantics, execution fitness and licensing separately for each asset.

See the [Python exchange contract](PYTHON.md) for exact input shapes and the [release status](../RELEASE-STATUS.md) for the supported scope.
