# پایلوت خواندن GitHub عمومی | Public GitHub read pilot

در ۳ دسامبر ۲۰۲۶، UIEE دو فایل عمومی همین مخزن را بدون توکن و بدون API
پولی، از مسیر رسمی GitHub خواند. هر دو پاسخ با بایت‌های همان فایل در یک
کامیت ثابت مطابقت داشت و برای هر فایل یک شاهد دقیق فارسی یا انگلیسی پیدا شد.
برای آزمایش محدودیت، یک رکورد مصنوعیِ خارج از فهرست را **محلی** به بسته
اضافه کردیم و ابزار آن را رد کرد؛ برای آن رکورد هیچ درخواست شبکه‌ای انجام نشد.

**Boundary:** This is a two-file, read-only, public GitHub pilot. It does not
test private-provider grants, account-wide access, external repos, automatic
retrieval, semantic acceptance or release eligibility.

| File | Bytes | Exact match (Unicode offsets, end exclusive) | SHA-256 |
| --- | ---: | --- | --- |
| `QUICKSTART.fa.md` | 2,763 | S01 [585,595) `گزارش پوشش` | `12ffa323a56129ef192f344488a7a3a2182248b51aaf1a890c72fcafa3733715` |
| `RELEASE-STATUS.md` | 1,290 | S02 [521,553) `Automatic account-wide discovery` | `575b364da88c9ee0243c8b1bc4664777393792b353c81f13c1c0b3342fa33a21` |

Public source commit: `78d1ed67662148db8dcbbe4c6d7eba0b3ac23a7c`.  
Coverage: `ALLOWLIST_COMPLETE` (2/2 requested public files only).  
Locally denied record: `HOST_UNLISTED_OR_REPEATED`.  
Plan digest: `acfe1b6687f6f845c964f7189186cc5d74e43de402988ef7f4be5bca012abe88`.  
Authorization is `OPERATOR_ASSERTED_UNSIGNED`; `account_coverage_verified=false`;
`release_authorized=false`. The receipt's timestamp-dependent digests vary on rerun;
the plan and file digests are deterministic at this ref.

## Reproduce

Use a full checkout containing the pinned public commit, then install the
candidate (`python -m pip install --no-deps .`). The two request paths are
literal and curl does not follow redirects. The harness consumes the returned
JSON envelopes, independently compares bytes with the pinned Git objects,
then repacks the approved inputs into the host importer. It uploads nothing.

```sh
set -eu
ref=78d1ed67662148db8dcbbe4c6d7eba0b3ac23a7c
out=$(mktemp -d)
for path in RELEASE-STATUS.md QUICKSTART.fa.md; do
  curl --fail --silent --show-error --max-time 10 \
    -H 'Accept: application/vnd.github+json' \
    "https://api.github.com/repos/saleheebrahimi2029-hub/universal-extraction-engine/contents/$path?ref=$ref" \
    > "$out/$path.json"
done
python examples/github_public_pilot.py "$out"
```

[GitHub Contents API contract](https://docs.github.com/en/rest/repos/contents#get-repository-content).
This pilot does not create a persistent connector, grant, or recovery service.
The next steps remain real, separately authorized host integration and replay
and recovery at scale, followed by independent semantic/reuse acceptance.

Validation: 48/48 local tests on Python 3.12, including two new checks of
response metadata and pinned byte matching. No hosted cross-platform run.
