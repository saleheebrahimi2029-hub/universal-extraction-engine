# UIEE | گزارش تحویل فنی · Engineering delivery

**وضعیت / Status:** پیش‌نویس 0.1.0a2 برای بازبینی، نه انتشار پایدار.  
Draft 0.1.0a2 for review, not a stable release.

## نتیجه برای مالک

موتور در این مرحله خروجی‌های پیشنهادی را به شاهد دقیق وصل می‌کند،
برای استفادهٔ تکراری از یک بخش متن به عنوان شاهد چند فیلد، مانع ساخت
می‌گذارد و اکنون می‌تواند دقت و پوششِ برچسب‌های استخراج‌شده را بدون API پولی
اندازه بگیرد. آمار بر اساس هر زبان (فارسی/انگلیسی) و هر دسته جداست.
این ابزار هنوز خودش منابع میزبان را نمی‌خواند، برچسب‌ها را تولید نمی‌کند و
تطابق نقل‌قول را معادل درستی معنا نمی‌گیرد.

| شواهد اجرا / Executed checks | نتیجه / Result |
| --- | --- |
| Linux, offline candidate install; `pip check` | Passed |
| Candidate regression | 34/34 passed |
| Existing a1 downloads and Wheel module comparison | 3/3 downloads; 3/3 modules verified |
| Synthetic scorer, Persian and English | 10 category rows + 1 hard-negative row per language |
| Installed candidate draft ZIP | `DRAFT_INTEGRITY_CHECKED`; authorization false |
| Draft candidate on macOS / Windows | Not rerun in this local receipt |
| Real-data independent acceptance | Not run |

نمونهٔ نتیجه در سناریوی مصنوعی: برای یک دسته با یک برچسب صحیحِ از قبل
آماده، TP=1، FP=0 و FN=0 است. در اجرای نمونه، برچسب‌ها عمداً از کلید
پاسخ گرفته شدند؛ ۱۰۰٪ در این نمونه، دقت موتور روی دادهٔ واقعی نیست.
معیارهای عددی روی دادهٔ مستقل شامل حداقل ۹۸٪ Precision، حداقل ۹۵٪ Recall
به تفکیک زبان و دسته، و صفر پذیرش در Hard Negative است.

## Remaining release gates · موانع تا انتشار

1. **Source coverage / پوشش منبع:** prove authorized host retrieval without
   export where supported, bounded access, and recovery at 100–10,000 conversations.
2. **Semantic acceptance / پذیرش معنایی:** freeze and independently label a
   representative FA/EN corpus; evaluate negation, unsupported/implicit and
   cross-source cases; verify no fabricated evidence. Exact matching alone
   does not prove truth.
3. **Reuse and lifecycle / استفادهٔ مجدد و چرخهٔ عمر:** run a separately
   authorized ABC plus external-source pilot, with examples across all ten
   categories; demonstrate independent execution, registry admission and lifecycle.
4. **Security and distribution / امنیت و انتشار:** independently assess
   leakage and critical defects, verify rights, reproduce built artifacts,
   record hashes and rollback procedures, then obtain release approval.

Engineering evidence and rerun instructions: [benchmark contract](BENCHMARK.md)
and [closure plan](PUBLIC-CLOSURE-PLAN.md). The implementation and Linux receipt
refer to commit `9e21176df8c2732eaa1f259b43de5eb250d43548`.

## گام بعدی اجرا شد / Host intake increment

[قرارداد و اجرای نمونهٔ ورود منابع میزبان](HOST-IMPORT.fa-en.md) اکنون مسیر
آفلاین ورود، ثبت موارد نرسیده و جلوگیری از ورود رکورد خارج از فهرست مجاز را
شرح می‌دهد. این گام جای اتصال زنده، مجوز امضاشده و پایلوت را نمی‌گیرد.
