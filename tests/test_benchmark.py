import copy
import json
import tempfile
import unittest
from pathlib import Path

from uiee.__main__ import main
from uiee.benchmark import CORPUS_SCHEMA, PREDICTION_SCHEMA, evaluate
from uiee.engine import Invalid, PROFILES, digest


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        rows = []
        for lang in ("en", "fa"):
            rows.extend({"id": f"{lang}.{cat}", "language": lang, "hard_negative": False,
                         "expected": [cat]} for cat in PROFILES)
            rows.append({"id": f"{lang}.negative", "language": lang, "hard_negative": True,
                         "expected": []})
        self.corpus = {"schema": CORPUS_SCHEMA, "corpus_kind": "SYNTHETIC", "cases": rows}
        self.preds = {"schema": PREDICTION_SCHEMA, "corpus_digest": digest(self.corpus),
                      "cases": [{"id": r["id"], "predicted": r["expected"][:]} for r in rows]}

    def test_all_categories_and_languages(self):
        r = evaluate(self.corpus, self.preds)
        self.assertTrue(r["numerical_thresholds_met"])
        self.assertEqual(r["evaluation_kind"], "SYNTHETIC_SMOKE_ONLY")
        self.assertFalse(r["release_authorized"])
        self.assertFalse(r["independent_acceptance_verified"])
        self.assertFalse(r["evidence_fabrication_checked"])
        self.assertEqual(len(r["languages"]["fa"]["categories"]), 10)

    def test_hard_negative_and_abstention(self):
        self.preds["cases"][0]["predicted"] = []
        self.preds["cases"][-1]["predicted"] = ["SKILL"]
        r = evaluate(self.corpus, self.preds)
        self.assertEqual(r["languages"]["fa"]["hard_negative_false_positive_cases"], 1)
        self.assertEqual(r["languages"]["en"]["categories"][next(iter(PROFILES))]["fn"], 1)
        self.assertFalse(r["numerical_thresholds_met"])

    def test_no_hard_negative_support_fails(self):
        self.preds["cases"].pop()
        self.corpus["cases"].pop()
        self.preds["corpus_digest"] = digest(self.corpus)
        self.assertFalse(evaluate(self.corpus, self.preds)["numerical_thresholds_met"])

    def test_corpus_digest_mismatch(self):
        self.corpus["cases"][0]["language"] = "fa"
        with self.assertRaisesRegex(Invalid, "BENCHMARK_CORPUS_DIGEST"):
            evaluate(self.corpus, self.preds)

    def test_duplicate_and_incomplete(self):
        bad = copy.deepcopy(self.preds)
        bad["cases"].pop()
        with self.assertRaisesRegex(Invalid, "BENCHMARK_INCOMPLETE"):
            evaluate(self.corpus, bad)
        bad = copy.deepcopy(self.preds)
        bad["cases"][1] = bad["cases"][0]
        with self.assertRaisesRegex(Invalid, "BENCHMARK_PREDICTION_ID"):
            evaluate(self.corpus, bad)

    def test_invalid_negative(self):
        self.corpus["cases"][-1]["expected"] = ["SKILL"]
        self.preds["corpus_digest"] = digest(self.corpus)
        with self.assertRaisesRegex(Invalid, "BENCHMARK_NEGATIVE"):
            evaluate(self.corpus, self.preds)

    def test_real_assertion_not_attestation(self):
        self.corpus["corpus_kind"] = "REAL_AUTHORIZED_ASSERTED"
        self.preds["corpus_digest"] = digest(self.corpus)
        r = evaluate(self.corpus, self.preds)
        self.assertEqual(r["evaluation_kind"], "UNVERIFIED_CORPUS_ASSERTION")
        self.assertFalse(r["release_authorized"])

    def test_exact_threshold_boundaries(self):
        rows = []
        predictions = []
        for nr in range(100):
            cid = f"pos.{nr}"
            rows.append({"id": cid, "language": "en", "hard_negative": False,
                         "expected": ["SKILL"]})
            predictions.append({"id": cid, "predicted": ["SKILL"] if nr < 95 else []})
        for nr in range(2):
            cid = f"fp.{nr}"
            rows.append({"id": cid, "language": "en", "hard_negative": False, "expected": []})
            predictions.append({"id": cid, "predicted": ["SKILL"] if nr == 0 else []})
        self.corpus["cases"] = rows
        self.preds["cases"] = predictions
        self.preds["corpus_digest"] = digest(self.corpus)
        scores = lambda: evaluate(self.corpus, self.preds)["languages"]["en"]["categories"]["SKILL"]
        self.assertEqual(scores()["recall"], .95)
        self.assertTrue(scores()["thresholds_met"])
        predictions[-1]["predicted"] = ["SKILL"]
        self.assertLess(scores()["precision"], .98)
        self.assertFalse(scores()["thresholds_met"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            corpus, preds, report = (Path(d) / name for name in ("c.json", "p.json", "r.json"))
            corpus.write_text(json.dumps(self.corpus), encoding="utf-8")
            preds.write_text(json.dumps(self.preds), encoding="utf-8")
            args = ["benchmark", str(corpus), str(preds), "-o", str(report)]
            self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(report.read_bytes()), evaluate(self.corpus, self.preds))
            self.assertEqual(main(args), 1)
