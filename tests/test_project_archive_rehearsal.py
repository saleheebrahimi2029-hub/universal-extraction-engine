import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

spec = importlib.util.spec_from_file_location(
    "project_archive_rehearsal",
    Path(__file__).resolve().parents[1] / "examples" / "project_archive_rehearsal.py",
)
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


class ProjectArchiveRehearsalTests(unittest.TestCase):
    def test_selected_histories_attachments_and_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = demo.rehearsal(Path(directory), 4_000_017)
        self.assertEqual(receipt["selected_projects"], 2)
        self.assertEqual(receipt["excluded_projects"], 1)
        self.assertEqual(receipt["max_part_bytes"], 4_000_000)
        self.assertEqual(receipt["resumed"], {"written": 2, "reused": 3})

    def test_not_one_excluded_member_is_opened(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            archive = directory / "fictional.zip"
            demo.fixture(archive, 101)
            open_member = ZipFile.open

            def only_selected(instance, member, *args, **kwargs):
                name = getattr(member, "filename", member)
                self.assertNotIn("fictional-excluded/", name)
                return open_member(instance, member, *args, **kwargs)

            with patch.object(ZipFile, "open", only_selected):
                result, _ = demo.recover(archive, directory / "output", demo.PROJECTS[:2])
                demo.verify(archive, directory / "output", result, demo.PROJECTS[:2])

    def test_scope_cannot_be_widened_and_missing_selection_has_no_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            archive, output = directory / "fictional.zip", directory / "output"
            demo.fixture(archive, 101)
            demo.recover(archive, output, demo.PROJECTS[:2])
            before = (output / "manifest.json").read_bytes()
            with self.assertRaises(ValueError):
                demo.recover(archive, output, demo.PROJECTS)
            self.assertEqual((output / "manifest.json").read_bytes(), before)
            with self.assertRaises(KeyError):
                demo.recover(archive, directory / "missing", ("absent",))
            self.assertFalse((directory / "missing" / "manifest.json").exists())

    def test_invalid_scope_rejected_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "not-opened.zip"
            output = Path(directory) / "not-created"
            for selection in ((), ("../out",), (demo.PROJECTS[0],) * 2):
                with self.subTest(selection=selection), self.assertRaises(ValueError):
                    demo.recover(archive, output, selection)
            self.assertFalse(output.exists())
