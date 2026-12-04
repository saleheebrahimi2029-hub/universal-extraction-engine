# UIEE | سرنخ‌یابی آفلاین در متن عادی · Offline text leads

این دستور روی متن فارسی یا انگلیسی که اجازهٔ پردازشش را دارید، نشانه‌های
واژگانی مربوط به ده نوع دارایی را پیدا می‌کند. هر سرنخ به دو خط متفاوت از
همان بند و موقعیت دقیق آن خط‌ها در متن وصل است. سرنخ پیشنهاد ساخت، تأیید
معنا یا مجوز انتشار نیست.

## Run from a private local workspace

```sh
uiee plan notes.txt --authorized -o plan.json
uiee text-leads plan.json --authorized -o leads.json
uiee text-leads-verify plan.json leads.json --authorized -o verify.json
```

No model, paid API, network, host enumeration, or code execution. The scan
accepts the existing validated, bounded Plan from explicitly permitted local
files or already authorized host snapshots. Respect the scope; a copied Plan
does not itself convey permission. Do not publish these JSON files if they
contain private material. Reports include limited exact quotations, not
full source files. Existing output paths are not overwritten.

For example, the plain sentences “The workflow trigger is a local receipt
arrival.” and “These workflow steps index the receipt and record an audit.”
on separate lines of the same paragraph surface a WORKFLOW hint. They do
not prove a workflow exists, can execute, or has approved rights.

- A category fires only when two distinct role cues occur on separate lines
  of the same bounded block; the detector abstains if multiple categories
  meet that condition. It does not join lines across blocks or sources.
- Quoted blocks, fences, explicit declarations, comments, questions,
  common negation/hedging phrases, and suspicious formatting have conservative
  denial or exclusion behavior. These checks do not understand general
  negation or all document syntax. The bilingual list is finite.
- At most 64 leads are returned in source order; the report states the full
  count and truncation. Where present, anchors carry the source digest,
  exact code-point offsets and hash of each original quoted line.
- Verification recomputes the report from the exact plan and versioned
  detector. Recomputing a forged report digest is not enough to verify it.
  This is not a signature, independent reviewer decision, or claimed
  truth. A reviewer must separately determine semantics and rights and
  assemble construction proposals if appropriate.

The tests use constructed positive cases for all ten categories in both
languages, and negative examples for mixed categories, duplicate cues,
quotation, hedging and cross-block pairing. The same implementation and
tests are not independent acceptance evidence. Recall is expected to be
limited on natural conversations, and false positives are possible.
No C09, C17, G07, G11, or release-eligibility claim follows.
