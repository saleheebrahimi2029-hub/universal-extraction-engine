# Universal Extraction Engine (UIEE)

UIEE turns authorized text sources into evidence-linked asset drafts. A compatible AI host interprets the sources and proposes findings. The public Python SDK checks the source hashes and exact spans, builds a profile-specific request, and validates and packages the proposed files.

The public release track is **Host Exchange 0.1.0a1**, a preview for review workflows. It uses Python 3.11 or newer and has no runtime dependencies or required paid API.

## Choose how to start

| What you want to do | Start here |
|---|---|
| Use UIEE in a compatible AI host | [Open the self-contained instructions](UIEE.md) or [download the portable skill](downloads/uiee-host-native-0.1.0a1.zip). |
| Run locally with Python | [Download the Wheel](downloads/uiee_host_exchange-0.1.0a1-py3-none-any.whl) or [get the source distribution](downloads/uiee_host_exchange-0.1.0a1.tar.gz). |
| Try the complete local workflow with synthetic input | [Run the executable example](#try-the-synthetic-example). |
| راه‌اندازی به فارسی | [راهنمای سریع فارسی](QUICKSTART.fa.md) |

## Install from the repository

With the repository files downloaded, run:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --no-deps downloads/uiee_host_exchange-0.1.0a1-py3-none-any.whl
uiee --help
```

In Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. You can also run `python -m uiee` inside the environment. The [download manifest](downloads/SHA256SUMS) records SHA-256 for each artifact.

## Try the synthetic example

```sh
python examples/demo.py --output demo-draft.zip
uiee verify demo-draft.zip -o demo-integrity.json
```

The example produces a reviewed SKILL hypothesis, a construction request, and a draft ZIP with its integrity report. It uses sample proposals supplied by the example so you can complete the workflow offline. For your own authorized text, use the [Python exchange guide](docs/PYTHON.md) with your authorized AI host.

## Supported scope

The public workflow covers ten asset categories with 258 section slots and 67 validation axes. Plan and search operate on explicit UTF-8 files. Discovery inside an AI host depends on the access granted to that host. Outputs are review drafts. Use the [release status](RELEASE-STATUS.md), [architecture](docs/ARCHITECTURE.md), and [security notes](SECURITY.md) for scope and operating details.
