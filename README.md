# Universal Extraction Engine (UIEE)

Public preview: Python host-exchange package `0.1.0a1` and host-native skill.

UIEE separates semantic reasoning by an authorized AI host from deterministic local evidence checking and draft packaging. The public Python implementation is dependency-free at runtime and does not contact a model or external service.

## Start here

- [Host-native workflow](UIEE.md) — use in an AI conversation environment with supported retrieval.
- [Portable skill](skills/uiee/SKILL.md) and [asset profiles](skills/uiee/references/asset-profiles.md).
- [Python workflow](docs/PYTHON.md) and [synthetic example](examples/demo.py).
- [Persian quick start](QUICKSTART.fa.md) and [release status](RELEASE-STATUS.md).

## Install

Python 3.11 or newer, from this repository checkout:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
uiee --help
python -m unittest discover -s tests -v
python examples/demo.py
```

The virtual environment activation command above is for POSIX shells. Build tooling requires setuptools; no mandatory paid API or runtime package dependencies.

## Pipeline

Explicit authorized UTF-8 files → source hashes and search → host proposals → exact evidence verification → review passports → construction request → host-generated files → structural validation → deterministic draft ZIP → integrity verification.

Ten categories, 258 required section slots, 67 verification axes. Missing or conflicting required evidence blocks construction. Asset claims and generated artifacts remain REVIEW_ONLY. This preview does not enumerate account history, automatically invoke an LLM, run untrusted generated code, or approve distribution. It is not the full private ACV SDK. Exact quotes and hashes are not proof of semantic truth or rights. See [SECURITY.md](SECURITY.md) for operating boundaries.
