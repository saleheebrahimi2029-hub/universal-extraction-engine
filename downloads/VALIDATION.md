# Public distribution validation

The original public Wheel was installed with dependencies disabled outside the source checkout. All three packaged runtime modules matched the repository source byte-for-byte. The source archive was installed in a separate environment.

| Distribution | Platform | Python | Unit tests | Complete synthetic workflow |
|---|---|---|---:|---|
| Wheel | Linux x86-64 | 3.11.18 | 18 passed | Draft ZIP built and verified |
| Wheel | Linux x86-64 | 3.12.14 | 18 passed | Draft ZIP built and verified |
| Wheel | Linux x86-64 | 3.13.5 | 18 passed | Draft ZIP built and verified |
| Source archive | Linux x86-64 | 3.12.14 | 18 passed | Draft ZIP built and verified |

The demo ZIP had the same SHA-256 in all four runs.

```text
a2fe2fb582b3957f1128cea2386c6b0123eff3bf8a1b1a84c6e83a03421a00a0
```

Verify the repository downloads with `python scripts/verify_downloads.py`. The configured CI matrix includes macOS and Windows. Results for those platforms depend on the hosted runs.
