# Contributing to the public UIEE preview

Keep changes consistent with the ten asset types and their versioned evidence contracts. Run the synthetic SDK workflow and CLI verification before opening a pull request. Add regression coverage for changes to source validation, archive verification, or the host exchange.

```sh
python -m pip install .
python -m unittest discover -s tests -v
python examples/demo.py --output demo-draft.zip
uiee verify demo-draft.zip -o demo-integrity.json
```

Use synthetic content for tests and pull requests. For suspected vulnerabilities, follow the [security reporting instructions](SECURITY.md).
