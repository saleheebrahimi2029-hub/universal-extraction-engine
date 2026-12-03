import copy
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from uiee import engine as e
from uiee.__main__ import main


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.txt"
        self.source.write_text("Observed purpose. روش نمونه. Independent input. Separate output.", encoding="utf-8")
        self.plan = e.plan([self.source], authorized=True)

    def proposal(self, category):
        text = self.plan["sources"][0]["text"]
        quotes = ["Observed purpose", "روش نمونه", "Independent input", "Separate output"]
        fields = []
        for field, quote in zip(e.profile(category)["fields"], quotes):
            start = text.index(quote)
            fields.append({"field": field, "source": "S01", "start": start,
                           "end": start + len(quote), "quote": quote})
        return {"plan_digest": self.plan["plan_digest"],
                "assets": [{"type": category, "name": "Synthetic fixture", "fields": fields}]}

    def draft(self, category):
        props = self.proposal(category)
        cid = e.review(self.plan, props)["assets"][0]["candidate_id"]
        req = e.construction_request(self.plan, props, cid)
        p = req["profile"]
        files = {name: "{}" if name.endswith(".json") else "def demo():\n    return 1\n" if name.endswith(".py") else "# Synthetic draft\n" for name in p["files"]}
        files["asset-spec.json"] = json.dumps({"schema": "uiee.asset-specification/v1", "type": category, "sections": {k: {"state": "UNKNOWN", "text": None, "evidence_ids": []} for k in p["sections"]}})
        files["verification-plan.json"] = json.dumps({"schema": "uiee.asset-verification-plan/v1", "type": category, "cases": [{"id": f"{axis}-{kind}", "axis": axis, "kind": kind, "method": "fixture", "input": 1, "expected": 1, "oracle": "manual", "fixture_kind": "SYNTHETIC"} for axis in p["axes"] for kind in ("POSITIVE", "NEGATIVE", "BOUNDARY")]})
        return props, cid, {"request_digest": req["request_digest"], "files": files}

    def test_profiles(self):
        self.assertEqual(len(e.PROFILES), 10)
        self.assertEqual(sum(len(e.profile(c)["sections"]) for c in e.PROFILES), 258)
        self.assertEqual(sum(len(e.profile(c)["axes"]) for c in e.PROFILES), 67)

    def test_all_ten_draft_paths(self):
        for category in e.PROFILES:
            with self.subTest(category=category):
                props, cid, response = self.draft(category)
                raw = e.package_draft(self.plan, props, cid, response)
                self.assertEqual(raw, e.package_draft(self.plan, props, cid, response))
                self.assertFalse(e.verify_archive(raw)["release_authorized"])
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(set(z.namelist()), set(e.profile(category)["files"]) | {"MANIFEST.json"})

    def test_permission_required(self):
        with self.assertRaises(e.Invalid): e.plan([self.source])

    def test_duplicate_source(self):
        with self.assertRaises(e.Invalid): e.plan([self.source, self.source], authorized=True)

    def test_secret_denied(self):
        self.source.write_text("sk-" + "x" * 25)
        with self.assertRaises(e.Invalid): e.plan([self.source], authorized=True)

    def test_mutated_plan(self):
        self.plan["sources"][0]["text"] += " altered"
        with self.assertRaises(e.Invalid): e.review(self.plan, self.proposal("SKILL"))

    def test_scope_replay_denied(self):
        props = self.proposal("SKILL"); props["plan_digest"] = "wrong"
        with self.assertRaises(e.Invalid): e.review(self.plan, props)

    def test_fabricated_quote(self):
        props = self.proposal("SKILL"); props["assets"][0]["fields"][0]["quote"] = "invented"
        with self.assertRaises(e.Invalid): e.review(self.plan, props)

    def test_lead_not_constructed(self):
        props = self.proposal("SKILL"); props["assets"][0]["fields"].pop()
        asset = e.review(self.plan, props)["assets"][0]
        self.assertEqual(asset["state"], "DISCOVERY_LEAD")
        with self.assertRaises(e.Invalid): e.construction_request(self.plan, props, asset["candidate_id"])

    def test_none(self):
        self.assertEqual(e.review(self.plan, {"plan_digest": self.plan["plan_digest"], "assets": []})["assets"], [])

    def test_extra_path(self):
        p, c, r = self.draft("ENGINE"); r["files"]["../bad"] = "x"
        with self.assertRaises(e.Invalid): e.package_draft(self.plan, p, c, r)

    def test_bad_python(self):
        p, c, r = self.draft("ENGINE"); r["files"]["implementation.py"] = "def x("
        with self.assertRaises(e.Invalid): e.package_draft(self.plan, p, c, r)

    def test_bad_section(self):
        p, c, r = self.draft("SKILL"); spec = json.loads(r["files"]["asset-spec.json"]); spec["sections"].pop("procedure"); r["files"]["asset-spec.json"] = json.dumps(spec)
        with self.assertRaises(e.Invalid): e.package_draft(self.plan, p, c, r)

    def test_bad_verification(self):
        p, c, r = self.draft("SKILL"); spec = json.loads(r["files"]["verification-plan.json"]); spec["cases"] = spec["cases"][:1]; r["files"]["verification-plan.json"] = json.dumps(spec)
        with self.assertRaises(e.Invalid): e.package_draft(self.plan, p, c, r)

    def test_bad_zip(self):
        p, c, r = self.draft("SKILL"); raw = e.package_draft(self.plan, p, c, r)
        with self.assertRaises(e.Invalid): e.verify_archive(raw[:50])

    def test_search_unicode(self):
        match = e.search(self.plan, "روش نمونه")["matches"][0]
        self.assertEqual(match["quote"], "روش نمونه")

    def test_duplicate_json(self):
        with self.assertRaises(e.Invalid): e.decode(b'{"a":1,"a":2}')

    def test_cli_no_overwrite(self):
        output = self.root / "plan.json"
        self.assertEqual(main(["plan", str(self.source), "--authorized", "-o", str(output)]), 0)
        old = output.read_bytes()
        self.assertEqual(main(["plan", str(self.source), "--authorized", "-o", str(output)]), 1)
        self.assertEqual(output.read_bytes(), old)


if __name__ == "__main__": unittest.main()
