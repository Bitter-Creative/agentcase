#!/usr/bin/env python3
"""Regression tests for check_workspace_hygiene.py."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("workspace_hygiene", HERE / "check_workspace_hygiene.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class WorkspaceHygieneTests(unittest.TestCase):
    def make_workspace(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temp = tempfile.TemporaryDirectory()
        workspace = Path(temp.name)
        (workspace / ".tmp").mkdir()
        (workspace / "_OUTPUTS").mkdir()
        (workspace / "_OUTPUTS" / "README.md").write_text("# Outputs\n", encoding="utf-8")
        return temp, workspace

    def test_clean_workspace_passes(self) -> None:
        temp, workspace = self.make_workspace()
        self.addCleanup(temp.cleanup)
        self.assertEqual(MODULE.check_workspace(workspace), [])

    def test_forbidden_tool_state_fails(self) -> None:
        temp, workspace = self.make_workspace()
        self.addCleanup(temp.cleanup)
        (workspace / ".playwright-cli").mkdir()
        self.assertIn(".playwright-cli", " ".join(MODULE.check_workspace(workspace)))

    def test_nonempty_tmp_fails(self) -> None:
        temp, workspace = self.make_workspace()
        self.addCleanup(temp.cleanup)
        (workspace / ".tmp" / "old-task").mkdir()
        self.assertIn("old-task", " ".join(MODULE.check_workspace(workspace)))

    def test_unversioned_output_needs_no_manifest(self) -> None:
        temp, workspace = self.make_workspace()
        self.addCleanup(temp.cleanup)
        (workspace / "_OUTPUTS" / "report.html").write_text("ok", encoding="utf-8")
        self.assertEqual([], MODULE.check_workspace(workspace))

    def test_valid_versioned_output_passes(self) -> None:
        temp, workspace = self.make_workspace()
        self.addCleanup(temp.cleanup)
        (workspace / "_OUTPUTS" / "report_v1.0.html").write_text("ok", encoding="utf-8")
        (workspace / "_OUTPUTS" / "README.md").write_text(
            "- `report_v1.0.html` - final - bump: major - supersedes: none\n",
            encoding="utf-8",
        )
        self.assertEqual(MODULE.check_workspace(workspace), [])

    def test_root_checker_does_not_classify_content_by_filename(self) -> None:
        temp, workspace = self.make_workspace()
        self.addCleanup(temp.cleanup)
        (workspace / "_OUTPUTS" / "report_draft_v1.0.html").write_text("ok", encoding="utf-8")
        (workspace / "_OUTPUTS" / "README.md").write_text(
            "- `report_draft_v1.0.html` - final - bump: major - supersedes: none\n",
            encoding="utf-8",
        )
        self.assertEqual([], MODULE.check_workspace(workspace))

    def test_finder_metadata_is_ignored(self) -> None:
        temp, workspace = self.make_workspace()
        self.addCleanup(temp.cleanup)
        for folder in (workspace, workspace / "_OUTPUTS", workspace / ".tmp"):
            (folder / ".DS_Store").write_bytes(b"x")
        self.assertEqual([], MODULE.check_workspace(workspace))


if __name__ == "__main__":
    unittest.main()
