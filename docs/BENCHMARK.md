# UIEE acceptance measurement: offline baseline

This candidate adds a local scorer, not a classifier or independent acceptance.
No host credentials, source text, customer files, network access or paid API
are needed to run the scorer. The demo's predictions deliberately copy
synthetic labels; it proves only the scoring path.

```sh
python -m pip install --no-deps .
python examples/benchmark_demo.py benchmark-inputs
uiee benchmark benchmark-inputs/corpus.json benchmark-inputs/predictions.json -o benchmark-report.json
```

Use new paths. The CLI returns an error for structurally invalid input. A valid
report is written even when numerical gates fail; CI consumers must inspect
`numerical_thresholds_met`. No result authorizes release.

## Contract

- Corpus: schema `uiee.benchmark-corpus/v1`, corpus_kind `SYNTHETIC` or
  `REAL_AUTHORIZED_ASSERTED`, `cases` of objects with `id`, `language` (`fa`
  or `en`), `hard_negative` (Boolean) and `expected` (distinct category names).
- Predictions: schema `uiee.benchmark-predictions/v1`, `corpus_digest` (see
  `uiee.engine.digest(corpus)`), `cases` of objects with `id` and `predicted`.
  Include every corpus ID exactly once; use an empty list for abstention.
  IDs must be opaque ASCII tokens, not personal information or paths.
- Each (case, category) pair is one decision. Per-language, per-category
  precision is TP/(TP+FP), recall TP/(TP+FN); undefined metrics fail the
  numerical threshold. At least one hard-negative case is required in each
  language; any predicted category on that case fails the hard-negative gate.
  Thresholds use exact integer comparisons at 98% precision and 95% recall.
  CLI JSON inputs remain subject to the same engine size limits.
- Digest binds predictions to a corpus instance; it does not verify labeling
  independence, corpus permission or truth, provenance, evidence validity,
  population representativeness, or the identity/build that made predictions.

## Independent handoff checklist

1. Obtain separately authorized FA and EN inputs, including real ABC and a
   distinct approved source for the reuse pilot. Keep restricted source text
   and reviewer identity out of this public repository.
2. Ask an independent reviewer to agree sample sizes, label and freeze the
   corpus before observing engine predictions; include explicit, implicit,
   cross-source, ambiguous, denied-access, and hard-negative cases.
3. Freeze the model/host configuration and candidate build; capture one run
   with those exact inputs. Preserve the input and result digests and owner-only
   traceability records in the approved external environment.
4. Revisit false positives and missed assets, audit provenance and fabricated
   evidence separately, and independently verify rights/security/availability
   gates. Numeric results alone do not pass those checks. The scorer never sets
   `independent_acceptance_verified`, `evidence_fabrication_checked`, or
   `release_authorized` to true.

## Candidate validation receipt (2026-12-03 UTC)

An offline fresh venv installed this candidate on Linux/Python 3.12.16.
`pip check`, all 34 candidate tests, and the three immutable a1 download checks
passed. The installed scoring CLI generated this deterministic synthetic receipt:

```text
08e1ec9cbe1bd743033631026a8ab21ccc3286c894b56fc47a64442a74dbbb78  benchmark-report.json
```

There are 22 synthetic label rows: 10 category rows and one abstention row per
language, not 22 classified source texts. The report's two language matrices
passed numerical checks because the example supplies the expected labels as
predictions. The earlier installed-package draft ZIP still verifies with SHA-256
`a2fe2fb582b3957f1128cea2386c6b0123eff3bf8a1b1a84c6e83a03421a00a0` and
`release_authorized=false`. No cross-platform candidate CI or real corpus result
is asserted in this receipt.
