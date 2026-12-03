import base64
import hashlib
import importlib.util
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "github_public_pilot",
    Path(__file__).resolve().parents[1] / "examples" / "github_public_pilot.py",
)
pilot = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(pilot)


class PublicPilotTests(unittest.TestCase):
    def setUp(self):
        self.path = "RELEASE-STATUS.md"
        self.raw = "test داده".encode("utf-8")
        self.blob = hashlib.sha1(b"blob " + str(len(self.raw)).encode() + b"\0" + self.raw).hexdigest()
        self.response = {"type": "file", "path": self.path, "encoding": "base64",
                         "html_url": f"https://github.com/{pilot.REPO}/blob/{pilot.REF}/{self.path}",
                         "content": base64.b64encode(self.raw).decode(), "sha": self.blob,
                         "size": len(self.raw)}

    def test_valid_envelope(self):
        self.assertEqual(pilot.verify_response(self.response, self.path, self.raw), (self.raw, self.blob))

    def test_wrong_provenance_or_mutation_rejected(self):
        for key, value in (("sha", "0" * 40), ("size", 0), ("path", "other"),
                           ("html_url", "https://github.com/unknown"), ("type", "symlink")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                pilot.verify_response(dict(self.response, **{key: value}), self.path, self.raw)
        with self.assertRaises(ValueError):
            pilot.verify_response(self.response, self.path, b"not the immutable bytes")
