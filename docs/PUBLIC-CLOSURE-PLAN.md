# UIEE public source: remaining completion gates

This is a sequencing sheet, not a release approval. Changed public source is
an unreleased **Host Exchange 0.1.0a2** candidate; the shipped **0.1.0a1**
artifacts and checksums are retained. The published engine and any advanced
private SDK must not be conflated. This change carries no private code,
credentials or customer data.

| Wave | Deliverable | Pass evidence required |
| --- | --- | --- |
| 1. Evidence boundaries | Separate an exact anchor from construction eligibility and semantic acceptance. This PR adds a bounded distinct-span preflight. | The known repeated-quote hard negatives are denied across all ten categories in Persian and English; valid disjoint fixture demonstrations still build only review drafts. |
| 2. Host access and recovery | Versioned authorized host-source adapters for conversations and projects; declared scope, retry, incremental retrieval, unavailability reports; interoperable authorized file and connector inputs. | No account enumeration beyond granted scope; prove what was and was not accessible. Measure indexing, recovery and reconstruction on the prescribed 100–10,000 conversation range without implying direct access where a host does not provide it. |
| 3. Semantics and provenance | Evidence-linked candidate detection, negation/implicit inference, abstention, cross-conversation linkage, scope-bound passport and durable retrieval. | Independent per-category FA/EN corpus; precision at least 98% and recall at least 95% per category. Zero hard-negative false positives and fabricated evidence in the acceptance suite; full ten-category coverage. Distinct irrelevant spans are an explicit outstanding case, not assumed false-positive-free. |
| 4. Productization and reuse | Real artifacts, Builder/Critic/Repair, independent execution in an approved isolation boundary, evidence of reuse outside origin, library admission and lifecycle. | At least one real authorized example per category, ABC and other separately authorized pilot sources, re-run and reuse evidence, no automatic execution of host text or generated code. |
| 5. Acceptance and release | Rights, source and package provenance, rollback, audit, independent acceptance, controlled release/version/tag. | Zero critical security defects or unauthorized leakage; signed rights and release decisions; reproducible wheel/sdist, digests, independent acceptance and traceability. No API fees as a requirement for the base. |

The regression corpus in this PR tests duplication, overlap, nested spans, the
known unsupported candidate pattern, and draft-only outputs. It is not the
independent benchmark above. Production-readiness status stays NO-GO until all
applicable independent gates have witnessed results.

## Local reproduction for this source candidate

```sh
python scripts/verify_downloads.py --source-ref 78d1ed67662148db8dcbbe4c6d7eba0b3ac23a7c
python -m pip install .
python -m unittest discover -s tests -v
python examples/demo.py --output demo-draft-a2.zip
uiee verify demo-draft-a2.zip -o demo-integrity-a2.json
```

Never use real private corpora in GitHub test artifacts. Do not publish
candidate wheels, private candidate contents, user material or private source
paths on the basis of these tests.

## Evaluation implementation

This draft now includes an [offline benchmark scorer](BENCHMARK.md) and
a synthetic ten-category, two-language smoke run. These close tooling for
reproducible scoring, not the independent benchmark or the release gate.

## Host intake implementation

The [host intake adapter](HOST-IMPORT.fa-en.md) validates bounded snapshots
supplied by an authorized operator and reports allowlist coverage. It closes
the offline exchange portion of Wave 2, not provider integration, account
enumeration, durable recovery, or scale validation.

## Local recovery implementation

The [local corpus](CORPUS-RECOVERY.fa-en.md) adds bounded transactional intake,
exact FA/EN recovery, selected-plan reconstruction and local deletion fencing.
The [100–10,000 synthetic receipt](CORPUS-SCALE-RECEIPT.json) is a local
engineering witness, not real host scale, thread reconstruction, semantic
acceptance, or permission to release.

[Explicit declaration intake](EXPLICIT-DECLARATIONS.fa-en.md) extracts
machine-readable, author-declared evidence drafts. It is not proof of
generalized semantic extraction, independent label accuracy, or approval.

The [review passport](REVIEW-PASSPORT.fa-en.md) separates source correspondence
from semantics, authorship, rights, execution and independent approval.
Optional ZIP binding validates exact request linkage and archive integrity,
not independent reuse or acceptance.

The [selected-project archive rehearsal](PROJECT-ARCHIVE-REHEARSAL.fa-en.md)
exercises explicit two-of-three project scope, revision and branch metadata,
attachment dispositions, and hash-checked small-part recovery at a synthetic
700 MB volume. It is not a provider parser, mobile trial, or evidence of a
real host acceptance gate.

[Untagged-text lead discovery](TEXT-LEADS.fa-en.md) adds a conservative
bilingual review queue and exact-offset verifier. It does not create
construction proposals, interpret arbitrary negation, or satisfy any
independent semantic acceptance threshold.
