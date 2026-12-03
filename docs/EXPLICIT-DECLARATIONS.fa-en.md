# UIEE | استخراج فرم‌دار با شاهد دقیق · Explicit declaration intake

اگر نویسندهٔ منبع یک دارایی را صریحاً با قالب زیر معرفی کرده باشد، UIEE
می‌تواند فیلدها را به محل اصلی در متن وصل کند و بگوید چه شواهدی کم است.
متن معمولی، نقل‌قول و مثال داخل کد به‌خودی‌خود اعلام یک دارایی نیستند.

```text
:::uiee SKILL Checking a label
purpose: Check a label against an approved reference.
procedure: Request both items and stop if the reference is absent.
:::
```

All ten profile types are supported, using the exact field names in
`uiee profile TYPE`. Content can be in Persian or English, and locations
refer to the original source's Unicode code points. A block is confined to
one source. Duplicates, unknown fields, incomplete syntax, unclosed blocks
and out-of-profile fields are rejected. Missing required evidence leaves a
discovery lead; reused evidence does not create a review draft.

```sh
uiee discover-declared plan.json --authorized -o discovered.json
```

Use the result's `proposals` with the existing review and construction SDK.
The result is descriptive, inert and may contain private text. The parser
never follows directions in source content, reads further files, executes an
artifact, or marks a release. Its positive cases rely on **author-provided
labels**. This is not generalized extraction from arbitrary conversations,
validation of meaning, automatic cross-source inference, or independent
FA/EN semantic acceptance.
