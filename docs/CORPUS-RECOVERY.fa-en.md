# UIEE | بازیابی پایدار محلی · Local corpus recovery

**تحویل این مرحله:** بسته‌های کوچکِ تأییدشده را می‌شود در یک ذخیره‌گاه محلی
ثبت کرد، بعد از بازشدن مجدد فرایند متن اصلی و موقعیت دقیق عبارت‌های فارسی
و انگلیسی را پیدا کرد، و با انتخاب صریح حداکثر ۲۰ منبع دوباره یک Plan قابل
بازبینی ساخت. حذف محلی به میزبان یا نسخهٔ پشتیبان سرایت نمی‌کند.

This POSIX-only **review candidate** binds a single SQLite store to a host and
project. Each write accepts the existing bounded host interchange as input.
It is not a live connector, semantic index, transcript-history reconstructor,
cloud backup, signed authority, or proof of rights.

## Offline, no paid APIs

In a private POSIX workspace, after installing the candidate:

```sh
umask 077
mkdir -m 700 corpus
python examples/host_import_demo.py fixtures
# Match the host and project in the generated allowlist:
python -c 'import json; x=json.load(open("fixtures/allowlist.json")); print(x["host"], x["project"])'
uiee corpus-init corpus HOST PROJECT --authorized -o corpus/init.json
uiee corpus-ingest corpus fixtures/allowlist.json fixtures/bundle.json --authorized -o corpus/import.json
uiee corpus-find corpus HOST PROJECT 'روش نمونه' --authorized -o corpus/matches.json
uiee corpus-restore corpus HOST PROJECT SOURCE_ID --authorized -o corpus/recovered.json
```

Use actual opaque `SOURCE_ID` values from the accepted match or input.
Read `result["plan"]` with the existing Python SDK functions. A restore fails
on any missing, denied or expired selection; it never silently substitutes
another source. Search returns original code-point offsets and SHA-256 for
each hit. The search is literal and bounded, not semantic or token-ranked.

- Import commits a complete validated batch or none. Exact valid replay is
  inert. An explicit host denial, a conflicting revision, or an explicit
  `corpus-forget` fences the source ID locally. Temporary unavailability alone
  is not a revocation signal. An invalid bundle grants nothing; independent
  revocations must not be dispatched only via a potentially invalid bundle.
- Expired rows are excluded and an older clock is rejected after a recorded
  later clock; the operator cannot extend expiry by replaying or sending the
  same revision in a new unsigned manifest. No trusted time or signed host
  revocation feed is provided. Expired plaintext remains until local deletion.
- Current caps: 10,000 lifetime source IDs per store, 64,000,000 text bytes,
  20,000 distinct batches. Ordinary local file permissions protect access
  from other OS users only. The store is **plaintext**, not an encrypted
  vault; use only public/synthetic or otherwise properly protected data.
  The same OS account can read or modify its files. Do not share or sync the
  directory. Local forget is not guaranteed physical erasure, remote
  revocation, or erasure of previous exports, journals or backups.

## Reproducible synthetic scale witness

```sh
python examples/corpus_scale.py
```

The run imports 100, 1,000, and 10,000 **short fictional rows** in bounded
batches, recovers one exact Persian and one exact English hit at each size,
restores a review plan, and verifies that exact replay cannot revive a
forgotten record. The committed receipt contains no source text. This is
not a benchmark for large real conversations, independent semantics, hosted
recovery, or full account coverage. Recovery from a deliberately killed
uncommitted child is checked separately in the regressions.

## Remaining product gates

Real scoped provider authorization, signed renewal and revocation, incremental
connector refresh and complete thread reconstruction; independent FA/EN
semantic acceptance for all ten categories; approved artifact reuse and
lifecycle; independent security, rights and release signoffs. The stable
public download and its checksums stay unchanged. No final release is granted.
