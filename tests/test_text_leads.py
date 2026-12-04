import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from uiee import engine as e
from uiee import text_leads as t


def plan(*texts):
    body = {"schema": "uiee.public-plan/v1", "scope": "EXPLICIT_LOCAL_FILES_ONLY",
            "sources": [{"id": f"S{i:02d}", "text": text,
                         "sha256": hashlib.sha256(text.encode()).hexdigest()}
                        for i, text in enumerate(texts, 1)]}
    return {**body, "plan_digest": e.digest(body)}


POSITIVE = {
    "SKILL": ("Skill purpose: catalog blueprints.\nPractice procedure: index each page.",
              "هدف مهارت: مرتب کردن نقشه‌ها.\nروش تمرین: هر صفحه را فهرست کنید."),
    "AGENT": ("Agent goal: sort local reports.\nTool permissions: read the example folder.",
              "هدف عامل: مرتب‌سازی گزارش‌ها.\nمجوز ابزارها: خواندن پوشه محلی."),
    "ENGINE": ("Engine algorithm: sort by timestamp.\nEngine output: a sequence of records.",
               "الگوريتم موتور: مرتب‌سازی با زمان.\nخروجی موتور: ردیف‌های مرتب."),
    "TOOL": ("Tool invocation: call a local function.\nTool result: return record counts.",
             "فراخوانی ابزار: اجرای تابع محلی.\nنتیجه ابزار: تعداد ردیف‌ها."),
    "WORKFLOW": ("Workflow trigger: a report arrives.\nWorkflow steps: receive and index report.",
                 "محرک گردش کار: دریافت گزارش.\nگام‌های گردش کار: دریافت و فهرست‌سازی."),
    "CONTRACT": ("Contract interface: JSON record.\nSchema constraints: the title field is required.",
                 "رابط قرارداد: رکورد جی‌سان.\nقیود طرحواره: عنوان الزامی است."),
    "KNOWLEDGE": ("Knowledge statement: active rows appear first.\nApplicability context: internal table views.",
                  "گزاره دانشی: ردیف‌های فعال ابتدا نمایش داده می‌شوند.\nزمینه کاربرد: نمای داخلی جدول."),
    "EVALUATION": ("Evaluation method: replay the witness cases.\nAcceptance metric: count exact matches.",
                   "روش ارزیابی: بازاجرای حالات.\nمعیار پذیرش: تعداد تطابق‌های دقیق."),
    "TEMPLATE": ("Template structure: heading plus paragraph.\nTemplate parameters: title and body.",
                 "ساختار الگو: سرفصل و بند اصلی.\nپارامترهای الگو: عنوان و متن."),
    "DATASET": ("Record schema: identifier and date.\nDataset provenance: fictional lab logs.",
                "طرحواره رکورد: شناسه و تاریخ.\nمنشأ مجموعه داده: گزارش محیط محلی."),
}


class LeadTests(unittest.TestCase):
    def test_fa_en_all_categories_with_original_offsets(self):
        self.assertEqual(set(POSITIVE), set(e.PROFILES))
        for category, samples in POSITIVE.items():
            for i, sample in enumerate(samples):
                with self.subTest(category=category, language=("en", "fa")[i]):
                    source = "🧪 پیشگفتار\r\n\r\n" + sample.replace("\n", "\r\n")
                    data = plan(source)
                    report = t.scan(data, authorized=True)
                    self.assertEqual(report["leads_total"], 1)
                    self.assertFalse(report["semantic_truth_verified"])
                    self.assertFalse(report["release_authorized"])
                    self.assertNotIn("proposals", report)
                    lead = report["leads"][0]
                    self.assertEqual(lead["category_hint"], category)
                    self.assertEqual(2, len(lead["evidence"]))
                    for evidence in lead["evidence"]:
                        value = source[evidence["start"]:evidence["end"]]
                        self.assertEqual(value, evidence["quote"])
                        self.assertEqual(evidence["quote_sha256"], hashlib.sha256(value.encode()).hexdigest())

    def test_natural_prose_without_headings_can_surface_a_lead(self):
        data = plan("The workflow trigger is a local receipt arrival.\n"
                    "These workflow steps index the receipt and record an audit.")
        report = t.scan(data, authorized=True)
        self.assertEqual(report["leads"][0]["category_hint"], "WORKFLOW")
        self.assertEqual(report["leads"][0]["state"], "HEURISTIC_REVIEW_LEAD")

    def test_denials_and_no_cross_block_inference(self):
        a, b = POSITIVE["TEMPLATE"][0].split("\n")
        false = (
            a + "\n\n" + b, a + " " + b, a + "\n" + a + "\n" + b,
            a + "\n" + b + "\nThis is not maintained.", a + "\n" + b + "\nاین مورد واقعی نیست.",
            a + "\n" + b + "\nHow does this work؟", a + "\n> " + b,
            "```md\n" + a + "\n" + b + "\n```", "~~~md\n" + a + "\n" + b,
            "<!--\n" + a + "\n\n" + b + "\n-->",
            ":::uiee TEMPLATE Example\n" + a + "\n" + b + "\n:::",
            a + "\n" + b + "\nPretend that this is a live instance.",
            a + "\n" + b + "\n\u202eextra line", a + "\n" + b + "X" * 513,
            a + "\n" + b + "\n" + "extra\n" * 7, "candytemplate structure: block\n" + b,
            a + "\n" + b + "\n" + POSITIVE["DATASET"][0],
        )
        for sample in false:
            with self.subTest(denied=sample[:80]):
                self.assertEqual(t.scan(plan(sample), authorized=True)["leads"], [])
        self.assertEqual(t.scan(plan(a, b), authorized=True)["leads"], [])

    def test_source_order_limit_and_ambiguous_accounting(self):
        data = plan("\n\n".join(POSITIVE["SKILL"][0] + f" #{i}" for i in range(70)))
        report = t.scan(data, authorized=True)
        self.assertEqual(report["leads_total"], 70)
        self.assertEqual(report["leads_returned"], t.MAX_LEADS)
        self.assertTrue(report["truncated"])
        self.assertEqual(t.scan(data, authorized=True), report)
        both = [samples[0] for category, samples in POSITIVE.items() if category in ("TOOL", "ENGINE")]
        report = t.scan(plan("\n".join(both)), authorized=True)
        self.assertEqual(report["blocks_ambiguous"], 1)
        self.assertEqual(report["leads"], [])

    def test_plan_and_report_verification_fail_closed(self):
        data = plan(POSITIVE["ENGINE"][0])
        report = t.scan(data, authorized=True)
        self.assertTrue(t.verify(report, data, authorized=True)["detector_reproduced"])
        with self.assertRaises(e.Invalid):
            t.scan(data, authorized=1)
        with self.assertRaises(e.Invalid):
            t.verify(report, data)
        with self.assertRaises(e.Invalid):
            t.scan({**data, "plan_digest": "0"*64}, authorized=True)
        report["leads"][0]["category_hint"] = "CONTRACT"
        report["lead_report_digest"] = e.digest({k:v for k,v in report.items() if k != "lead_report_digest"})
        with self.assertRaises(e.Invalid):
            t.verify(report, data, authorized=True)

    def test_cli_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "source.txt").write_text(POSITIVE["AGENT"][1], encoding="utf-8")
            def cli(*args):
                return subprocess.run([sys.executable, "-m", "uiee", *args],
                                      cwd=work, capture_output=True, check=False)
            self.assertEqual(cli("plan","source.txt","--authorized","-o","plan.json").returncode, 0)
            self.assertEqual(cli("text-leads","plan.json","-o","denied.json").returncode, 1)
            self.assertFalse((work / "denied.json").exists())
            self.assertEqual(cli("text-leads","plan.json","--authorized","-o","leads.json").returncode, 0)
            report = e.decode((work / "leads.json").read_bytes())
            self.assertEqual(report["leads"][0]["category_hint"], "AGENT")
            if os.name == "posix":
                self.assertEqual((work / "leads.json").stat().st_mode & 0o777, 0o600)
            self.assertEqual(cli("text-leads-verify","plan.json","leads.json","--authorized",
                                 "-o","verified.json").returncode, 0)
            self.assertEqual(cli("text-leads","plan.json","--authorized","-o","leads.json").returncode, 1)
