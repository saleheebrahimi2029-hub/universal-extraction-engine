# UIEE host intake | ورود منابع میزبان

**آنچه تحویل شد:** اگر یک میزبان مجاز خروجی انتخاب‌شده را در قالب زیر
بدهد، UIEE می‌تواند آن را آفلاین بررسی کند، متن مجاز را به پلان قابل جست‌وجو
تبدیل کند و مشخص کند چه چیزی تحویل شد، چه چیزی رد شد و چه چیزی اصلاً
نرسید. این نسخه به هیچ حساب متصل نمی‌شود، چت‌های واقعی را نمی‌خواند و
اجازهٔ عبور از محدودیت دسترسی میزبان را نمی‌دهد. API پولی لازم نیست.

This is an offline interchange adapter, not a live ChatGPT/GitHub/Notion
connector and not evidence of coverage across an account. A provider can
emit this format only through its documented, separately authorized interface.
Create the allowlist through an independent operator-controlled step, not by
copying untrusted bundle claims. Hashes bind inputs; they do not authenticate
identity, verify consent, or enforce revocation of a previously written plan.

## Reproduce with synthetic data

```sh
python -m pip install --no-deps .
python examples/host_import_demo.py host-fixtures
uiee host-import host-fixtures/allowlist.json host-fixtures/bundle.json --authorized -o imported.json
```

Run in a private working directory. Outputs are new files, not overwrites.
The wrapper contains text; keep it private just like an ordinary plan.
For SDK integration use `result["plan"]` with the existing `search` and
`review` Python functions, and retain `result["receipt"]` separately for
coverage and lineage. The plan uses normal Unicode offsets. Identifiers in
the receipt must be opaque, without personal names, paths, or credentials.

Expected example: 3 allowed IDs; 1 imported conversation; 1 explicit
`HOST_DENIED` project note; 1 absent project note; `ALLOWLIST_PARTIAL`;
`account_coverage_verified=false`; `release_authorized=false`.
Completeness only means every **allowlisted** record was supplied and accepted.

## Contract and fail-closed behavior

- **Allowlist:** `{"schema":"uiee.host-allowlist/v1","host":…,"project":…,
  "not_before":…,"expires":…,"sources":[{"id":…,"kind":…,"revision":…,
  "text_sha256":…}]}`. Time values are Unix seconds, start inclusive, expiry
  exclusive, lifetime at most 24 hours. Each record binds an opaque ID,
  kind (`conversation` or `project_note`), revision and SHA-256 of the exact
  UTF-8 bytes. The importer requires the current operator authorization assertion.
- **Bundle:** `{"schema":"uiee.host-bundle/v1","host":…,"project":…,
  "allowlist_digest":…,"pages":[{"sequence":1,"final":true,"records":[…]}]}`.
  Use `uiee.engine.digest(allowlist)` to calculate the digest. Sequences
  begin at 1 and only the last page may have `final=true`. A record has
  `id`, `kind`, `revision`, and `status`. Include `text` only for
  `AVAILABLE`; absence has a separate accounting path. Explicit unavailable
  statuses are `NOT_RETURNED`, `HOST_DENIED`, `HOST_UNAVAILABLE`.
- **Reject:** missing authorization, scope/time/version/record mismatch,
  duplicate IDs, duplicate text (current plan constraint), unknown IDs,
  malformed pagination, extra fields, or content exceeding existing bounds.
  A rejected command writes no new output. Bundle format does not permit
  filesystem paths or fetch URLs. Received text is inert.
- **Bounds:** 20 pages, 20 allowlisted records, 128,000 UTF-8 bytes per record,
  1,000,000 source bytes total and CLI JSON size cap. No persistent staging,
  queue, retry, refresh, or signed grants. If no text is available, the report
  explicitly returns `plan=null`.

## What remains for the actual provider pilot

Select a provider/account boundary and approved API or host export-less
retrieval route, obtain the narrowly scoped access independently, and execute
a real read-only pilot with limitation receipts. Replace unsigned assertions
with verifiable host identity, expiry and revocation, cover incremental retry
and recovery, then measure the specified 100–10,000-conversation scale.
Independent semantics and release gates remain unchanged.

### Local candidate verification (2026-12-03 UTC)

A fresh offline candidate install on Linux/Python 3.12.16 passed
`pip check` and 46 tests, including 12 new host-intake tests. The three
download checks and original a1 Wheel modules still verified. The installed
CLI gave the 3/1/1/1 fixture result above; the Persian exact phrase
`روش نمونه` was found in S01 at Unicode offsets 21–30. The unrelated draft
ZIP still verified with SHA-256
`a2fe2fb582b3957f1128cea2386c6b0123eff3bf8a1b1a84c6e83a03421a00a0`.
Cross-platform candidate CI and real provider acceptance were not run.
