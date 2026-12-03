"""The public a2 candidate tests only bounded proof reuse, not semantic quality."""
import tempfile
import unittest
from pathlib import Path

from uiee import engine as e
from uiee.__main__ import main


class DistinctEvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def proposal(self, texts, category, field_quotes):
        paths = []
        for i, text in enumerate(texts):
            path = self.root / f"source-{i}.txt"
            path.write_text(text, encoding="utf-8")
            paths.append(path)
        plan = e.plan(paths, authorized=True)
        fields = []
        for field, source_number, quote in field_quotes:
            source = plan["sources"][source_number]
            start = source["text"].index(quote)
            fields.append({"field": field, "source": source["id"],
                           "start": start, "end": start + len(quote), "quote": quote})
        proposals = {"plan_digest": plan["plan_digest"], "assets": [
            {"type": category, "name": "Synthetic candidate", "fields": fields}
        ]}
        return plan, proposals

    def assert_blocked(self, plan, proposals):
        report = e.review(plan, proposals)
        asset = report["assets"][0]
        self.assertEqual(asset["state"], "EVIDENCE_REVIEW_REQUIRED")
        self.assertEqual(asset["evidence_issues"], ["INSUFFICIENT_DISTINCT_FIELD_EVIDENCE"])
        self.assertFalse(report["semantic_truth_verified"])
        self.assertFalse(report["release_authorized"])
        with self.assertRaisesRegex(e.Invalid, "UNRESOLVED_EVIDENCE"):
            e.construction_request(plan, proposals, asset["candidate_id"])
        with self.assertRaisesRegex(e.Invalid, "UNRESOLVED_EVIDENCE"):
            e.package_draft(plan, proposals, asset["candidate_id"], {})
        return asset

    def test_reused_irrelevant_quote_denies_all_ten_profiles_fa_en(self):
        for category in e.PROFILES:
            for text in ("We booked a table for dinner.", "برای شام یک میز رزرو کردیم."):
                with self.subTest(category=category, text=text):
                    args = self.proposal([text], category,
                                         [(f, 0, text) for f in e.profile(category)["fields"]])
                    self.assert_blocked(*args)

    def test_nested_and_partly_overlapping_clauses(self):
        for spans in (("Write the result after review", "the result"), ("Write the result", "result after review")):
            with self.subTest(spans=spans):
                self.assert_blocked(*self.proposal(["Write the result after review."], "SKILL",
                                    [("purpose", 0, spans[0]), ("procedure", 0, spans[1])]))

    def test_repeated_text_in_different_sources_is_still_reuse(self):
        self.assert_blocked(*self.proposal(["Note: SAME PROOF.", "Archive: same   proof."], "SKILL",
                            [("purpose", 0, "SAME PROOF"), ("procedure", 1, "same   proof")]))

    def test_same_document_disjoint_clauses_build_only_draft(self):
        line = "هدف: بررسی برچسب. روش: مقایسه با مرجع."
        plan, props = self.proposal([line], "SKILL",
                                   [("purpose", 0, "بررسی برچسب"), ("procedure", 0, "مقایسه با مرجع")])
        report = e.review(plan, props)
        a = report["assets"][0]
        self.assertEqual(a["state"], "REVIEW_DRAFT")
        self.assertFalse(report["semantic_truth_verified"])
        self.assertEqual(e.construction_request(plan, props, a["candidate_id"])["candidate"], a)

    def test_nonoverlap_solver_does_not_fail_first_alternative(self):
        # A greedy first-choice would take the broad first clause and fail.
        plan, props = self.proposal(["The first method; second purpose."], "SKILL",
             [("purpose", 0, "The first method"), ("purpose", 0, "second purpose"),
              ("procedure", 0, "first method")])
        a = e.review(plan, props)["assets"][0]
        self.assertEqual(a["state"], "REVIEW_DRAFT")
        # Conflicting field values still block construction independently.
        self.assertEqual(a["conflicts"], ["purpose"])
        with self.assertRaisesRegex(e.Invalid, "UNRESOLVED_EVIDENCE"):
            e.construction_request(plan, props, a["candidate_id"])

    def test_cli_denies_without_creating_output(self):
        plan, props = self.proposal(["We booked a table."], "SKILL",
                                    [("purpose", 0, "booked a table"), ("procedure", 0, "booked a table")])
        a = self.assert_blocked(plan, props)
        p, q, out = (self.root / x for x in ("plan.json", "props.json", "request.json"))
        p.write_bytes(e.encode(plan))
        q.write_bytes(e.encode(props))
        self.assertEqual(main(["construct", str(p), str(q), a["candidate_id"], "-o", str(out)]), 1)
        self.assertFalse(out.exists())

    def test_distinct_irrelevant_spans_are_not_semantically_certified(self):
        plan, props = self.proposal(["We booked a table. Dinner starts at seven."], "SKILL",
             [("purpose", 0, "booked a table"), ("procedure", 0, "Dinner starts at seven")])
        report = e.review(plan, props)
        self.assertEqual(report["assets"][0]["state"], "REVIEW_DRAFT")
        self.assertFalse(report["semantic_truth_verified"])
        self.assertFalse(report["release_authorized"])
