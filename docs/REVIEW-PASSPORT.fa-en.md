# UIEE | شناسنامهٔ قابل بازبینی · Review passport

برای یک دارایی، شناسنامه نشان می‌دهد به کدام نسخهٔ منبع، کدام بازه‌های
متن و کدام پیش‌نویس وابسته است. متن و نام دارایی در شناسنامه تکرار
نمی‌شوند. با ارائهٔ همان ورودی‌ها، ابزار همهٔ شواهد را دوباره می‌سنجد.
صرفاً محاسبهٔ دوبارهٔ هش یک شناسنامهٔ تغییرکرده برای قبول شدن کافی نیست.

```sh
uiee passport plan.json proposals.json CANDIDATE_ID --authorized -o card.json
uiee passport-verify plan.json proposals.json card.json --authorized -o check.json
```

Provide `--draft DRAFT.zip` to both commands if an existing review ZIP is
part of the claim. A draft from another candidate is rejected. A passport
without an attached ZIP describes only the review evidence. Reports export
the source slot, SHA-256, original coordinates, field code and evidence digest,
not quotations or candidate names. Do not treat those identifiers as anonymous
if the underlying source is sensitive.

The six distinct assertions are source correspondence, meaning, authorship,
usage rights, runtime validation, and independent review. Only the first is
verified here against supplied source. A bound ZIP has internal member-digest
integrity and construction-request linkage, not verified authorship, safe
execution, or professional acceptance. Digests are not signatures. The
passport cannot approve a release, grant ingestion rights, or register a
canonical asset.
