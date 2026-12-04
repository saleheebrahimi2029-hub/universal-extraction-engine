# UIEE | تمرین بازیابی پروژه‌های منتخب · Selected-project recovery rehearsal

**فقط تمرین ساختگی، نه ابزار دریافت از ChatGPT.** این اجرا بدون حساب،
اینترنت، دادهٔ واقعی یا API پولی است. تاریخ پیام، ویرایش، شاخهٔ دیگر
و وضعیت سه نوع پیوست در دو پروژهٔ ساختگی بازسازی شد. هیچ عضو داده‌ای
از پروژهٔ سوم باز یا کپی نشد. بخش خراب و بخش حذف‌شده بعد از بازاجرا
دوباره ساخته شدند؛ بقیهٔ بخش‌ها پس از کنترل هش دست‌نخورده ماندند.

Run from a source checkout with Python 3.11 or newer:

```sh
python examples/project_archive_rehearsal.py
python examples/project_archive_rehearsal.py --attachment-bytes 700000000
```

The example creates and removes its own temporary fixture and outputs. It
takes no input archive, credentials or network connection. Budget about
1.43 GB of temporary space for the large run. The made-up ZIP uses a project
manifest, message mapping with parent/child pointers, an active node and
edit lineage. The scope test spies on which member bodies are opened; the
central directory metadata is still read. Selected history is checked
byte-for-byte, and the fixture asserts branch, revision, timestamps and
the distinct statuses present, missing and unavailable. Present
attachments are verified in order against their original bytes and SHA-256.
Unselected payload is not read. Scope is fixed on resume, even if the
previous attempt did not produce a manifest.

The [Linux receipt](PROJECT-ARCHIVE-REHEARSAL-RECEIPT.json) is one run, not
a service-level claim. It uses a 700,003,284-byte stored fixture archive
and writes 178 parts, each at most 4,000,000 bytes, plus a small manifest
and scope file. After deliberately removing one part and corrupting
another, recovery verified and reused 176 parts and rebuilt the other two.
Resume scans input again; it does **not** resume a browser or HTTP transfer.
The graph metadata is small; the volume is mostly one attachment, not large
real conversation histories. The command reports measured Linux peak process
RSS and timings, not machine-wide page cache or device/storage savings.
Atomic replacement covers an ordinary process interruption on the same
filesystem, not power-loss durability or hostile local access.

ZIP layout, attachment flags and edit metadata are fictional. No observed
ChatGPT export compatibility, scoped host consent, mobile Safari download,
genuine project or real recovery gate is implied. Small part size alone
does not demonstrate delivery on iPhone. When independently permitted, the
next acceptance step is a limited real project sample with a verified
host scope and a human completeness comparison, not another full-account
export. This witness changes no release-gate result.
