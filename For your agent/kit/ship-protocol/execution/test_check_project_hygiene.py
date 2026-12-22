#!/usr/bin/env python3
"""Regression tests for check_project_hygiene.template.py."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("hygiene", HERE / "check_project_hygiene.template.py")
assert SPEC and SPEC.loader
HYGIENE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HYGIENE)


class HygieneTests(unittest.TestCase):
    def project(self) -> tuple[tempfile.TemporaryDirectory, Path]:
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        (root / ".tmp").mkdir()
        (root / "output").mkdir()
        (root / "output" / "README.md").write_text("# Output\n", encoding="utf-8")
        return temp, root

    def report(self, root: Path):
        rep = HYGIENE.Report(quiet=True)
        HYGIENE.check_project(root, rep)
        return rep

    def test_clean_empty_project(self):
        temp, root = self.project()
        self.addCleanup(temp.cleanup)
        rep = self.report(root)
        self.assertFalse(rep.errors or rep.warnings)

    def test_nonempty_tmp_fails(self):
        temp, root = self.project()
        self.addCleanup(temp.cleanup)
        (root / ".tmp" / "qa.png").write_bytes(b"x")
        self.assertTrue(any("not empty" in item for item in self.report(root).errors))

    def test_forbidden_root_directory_fails(self):
        temp, root = self.project()
        self.addCleanup(temp.cleanup)
        (root / ".playwright-cli").mkdir()
        self.assertTrue(any("tool-state" in item for item in self.report(root).errors))

    def test_finder_metadata_is_ignored_everywhere(self):
        temp, root = self.project()
        self.addCleanup(temp.cleanup)
        (root / "inputs").mkdir()
        for folder in (root, root / "inputs", root / "output", root / ".tmp"):
            (folder / ".DS_Store").write_bytes(b"x")
        rep = self.report(root)
        self.assertFalse(rep.errors or rep.warnings)

    def test_versioned_finals_need_no_manifest(self):
        temp, root = self.project()
        self.addCleanup(temp.cleanup)
        (root / "output" / "proposal_v1.3.pdf").write_bytes(b"x")
        (root / "output" / "assets_v2.0").mkdir()
        (root / "output" / "README.md").write_text("- `deleted_v1.0.html` - final\n", encoding="utf-8")
        rep = self.report(root)
        self.assertFalse(rep.errors or rep.warnings)

    def test_unversioned_or_draft_names_warn_without_failing(self):
        temp, root = self.project()
        self.addCleanup(temp.cleanup)
        (root / "output" / "report.html").write_text("ok", encoding="utf-8")
        (root / "output" / "proposal_draft_v1.0.pdf").write_bytes(b"x")
        rep = self.report(root)
        self.assertFalse(rep.errors)
        self.assertEqual(1, len(rep.warnings))
        self.assertIn("report.html", rep.warnings[0])
        self.assertIn("proposal_draft_v1.0.pdf", rep.warnings[0])

    def test_technical_artifact_in_output_fails(self):
        temp, root = self.project()
        self.addCleanup(temp.cleanup)
        (root / "output" / "screenshots").mkdir()
        self.assertTrue(any("technical artifacts" in item for item in self.report(root).errors))


if __name__ == "__main__":
    unittest.main()
