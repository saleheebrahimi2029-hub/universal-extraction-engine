import copy
import importlib.util
import json
import tempfile
import time
import unittest
from pathlib import Path

from uiee.__main__ import main
from uiee.engine import Invalid, digest, search
from uiee.host_import import import_bundle

_demo_path = Path(__file__).resolve().parents[1] / "examples" / "host_import_demo.py"
_spec = importlib.util.spec_from_file_location("host_import_demo", _demo_path)
_demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_demo)


class HostImportTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_800_000_000
        self.scope, self.bundle = _demo.fixture(self.now)

    def ingest(self):
        return import_bundle(self.scope, self.bundle, authorized=True, now=self.now)

    def test_partial_has_lineage_and_search(self):
        result = self.ingest()
        receipt = result["receipt"]
        self.assertEqual(receipt["coverage"], "ALLOWLIST_PARTIAL")
        self.assertEqual(receipt["missing_ids"], ["n.002"])
        self.assertEqual(receipt["reported_unavailable"], {"n.001": "HOST_DENIED"})
        self.assertEqual(receipt["lineage"][0]["host_source"], "c.001")
        self.assertEqual(receipt["lineage"][0]["plan_source"], "S01")
        self.assertEqual(receipt["plan_digest"], result["plan"]["plan_digest"])
        self.assertEqual(search(result["plan"], "روش نمونه")["matches"][0]["quote"], "روش نمونه")
        self.assertFalse(receipt["account_coverage_verified"])
        self.assertFalse(receipt["release_authorized"])

    def test_complete_applies_only_to_allowlist(self):
        del self.bundle["pages"][1]
        self.bundle["pages"][0]["final"] = True
        self.scope["sources"] = self.scope["sources"][:1]
        self.bundle["allowlist_digest"] = digest(self.scope)
        receipt = self.ingest()["receipt"]
        self.assertEqual(receipt["coverage"], "ALLOWLIST_COMPLETE")
        self.assertFalse(receipt["account_coverage_verified"])

    def test_without_authorization_fails_before_parsing(self):
        with self.assertRaisesRegex(Invalid, "HOST_AUTHORIZATION_REQUIRED"):
            import_bundle(None, None)

    def test_expired_or_not_yet_valid(self):
        n = self.now
        for current in (n - 2, n + 1800):
            with self.subTest(current=current), self.assertRaisesRegex(Invalid, "HOST_SCOPE_EXPIRED"):
                import_bundle(self.scope, self.bundle, authorized=True, now=current)

    def test_other_project_and_replayed_allowlist(self):
        self.bundle["project"] = "other"
        with self.assertRaisesRegex(Invalid, "HOST_SCOPE_MISMATCH"):
            self.ingest()
        self.bundle["project"] = "demo"
        self.scope["expires"] += 1
        with self.assertRaisesRegex(Invalid, "HOST_SCOPE_MISMATCH"):
            self.ingest()

    def test_unknown_then_repeated_id(self):
        row = self.bundle["pages"][0]["records"][0]
        self.bundle["pages"][1]["records"].append(dict(row, id="not.allowed"))
        with self.assertRaisesRegex(Invalid, "HOST_UNLISTED_OR_REPEATED"):
            self.ingest()
        self.bundle["pages"][1]["records"][-1] = copy.deepcopy(row)
        with self.assertRaisesRegex(Invalid, "HOST_UNLISTED_OR_REPEATED"):
            self.ingest()

    def test_changed_revision_and_text(self):
        row = self.bundle["pages"][0]["records"][0]
        row["revision"] = "v2"
        with self.assertRaisesRegex(Invalid, "HOST_RECORD_SCOPE"):
            self.ingest()
        row["revision"] = "v1"
        row["text"] += " changed"
        with self.assertRaisesRegex(Invalid, "HOST_TEXT_CHANGED"):
            self.ingest()

    def test_oversized_payload_denied(self):
        self.bundle["pages"][0]["records"][0]["text"] = "a" * 128_001
        with self.assertRaisesRegex(Invalid, "TEXT_LIMIT_OR_SECRET"):
            self.ingest()

    def test_unavailable_cannot_carry_text(self):
        row = self.bundle["pages"][1]["records"][0]
        row["text"] = "Must not flow"
        with self.assertRaisesRegex(Invalid, "HOST_UNAVAILABLE_RECORD"):
            self.ingest()

    def test_bad_or_incomplete_pagination(self):
        self.bundle["pages"].reverse()
        with self.assertRaisesRegex(Invalid, "HOST_PAGE_SEQUENCE_OR_FINAL"):
            self.ingest()
        self.bundle["pages"].reverse()
        self.bundle["pages"].pop()
        with self.assertRaisesRegex(Invalid, "HOST_PAGE_SEQUENCE_OR_FINAL"):
            self.ingest()

    def test_no_available_records(self):
        self.bundle["pages"].pop(0)
        self.bundle["pages"][0]["sequence"] = 1
        result = self.ingest()
        self.assertIsNone(result["plan"])
        self.assertEqual(result["receipt"]["missing_ids"], ["c.001", "n.002"])

    def test_cli_does_not_write_when_denied_or_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            scope, bundle = _demo.fixture(int(time.time()))
            m, b, o = (Path(temp) / path for path in ("m.json", "b.json", "o.json"))
            m.write_text(json.dumps(scope), encoding="utf-8")
            b.write_text(json.dumps(bundle), encoding="utf-8")
            args = ["host-import", str(m), str(b), "-o", str(o)]
            self.assertEqual(main(args), 1)
            self.assertFalse(o.exists())
            self.assertEqual(main(args + ["--authorized"]), 0)
            data = o.read_bytes()
            self.assertEqual(json.loads(data)["receipt"]["imported_source_count"], 1)
            self.assertEqual(main(args + ["--authorized"]), 1)
            self.assertEqual(o.read_bytes(), data)
