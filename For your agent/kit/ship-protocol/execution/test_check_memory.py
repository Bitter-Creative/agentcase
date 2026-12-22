#!/usr/bin/env python3
"""Regression tests for the canonical check_memory template."""

from __future__ import annotations

import datetime as dt
import importlib.util
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
CHECKER = HERE / "check_memory.template.py"
SPEC = importlib.util.spec_from_file_location("check_memory_template", CHECKER)
assert SPEC is not None and SPEC.loader is not None
CHECK_MEMORY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK_MEMORY)

MARKER = "<!-- memory-read-order: findings, task_plan, progress, decisions -->\n"
V3_MARKER = "<!-- memory-read-order: STATUS, decisions -->\n"
TODAY = dt.date(2026, 8, 28)


class CheckerFixture:
    def __init__(
        self,
        findings: str,
        progress_entries: list[str] | None = None,
        agents: str | None = MARKER,
        claude: str | None = None,
    ) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        memory = self.root / "memory"
        memory.mkdir()
        entries = progress_entries or ["## 2026-08-28 - Test\n- Knowledge triage: none\n"]
        (memory / "findings.md").write_text(findings, encoding="utf-8")
        (memory / "progress.md").write_text(
            "# Progress\n<!-- knowledge-triage-required-from: 2026-08-28 -->\n" + "\n".join(entries),
            encoding="utf-8",
        )
        (memory / "task_plan.md").write_text("# Task Plan\n", encoding="utf-8")
        (memory / "decisions.md").write_text("# Decisions\n", encoding="utf-8")
        if agents is not None:
            (self.root / "AGENTS.md").write_text(agents, encoding="utf-8")
        if claude is not None:
            (self.root / "CLAUDE.md").write_text(claude, encoding="utf-8")

    def check(self):
        report = CHECK_MEMORY.Report(quiet=True)
        memory = self.root / "memory"
        live, retired = CHECK_MEMORY.check_findings(memory / "findings.md", self.root, TODAY, report)
        CHECK_MEMORY.check_progress(memory / "progress.md", live, retired, TODAY, report)
        CHECK_MEMORY.check_bootstrap(self.root, report)
        if CHECK_MEMORY.is_v3(self.root):
            CHECK_MEMORY.check_task_plan(memory / "task_plan.md", TODAY, report)
        CHECK_MEMORY.check_pointers(self.root, report)
        return report

    def close(self) -> None:
        self.tmp.cleanup()


class CheckMemoryRegressionTests(unittest.TestCase):
    def fixture(self, *args, **kwargs) -> CheckerFixture:
        fixture = CheckerFixture(*args, **kwargs)
        self.addCleanup(fixture.close)
        return fixture

    def test_valid_project_is_clean(self) -> None:
        findings = (
            "# Findings\n## Findings\n### F-001 - Test [confirmed]\n"
            "- Claim: true\n- Evidence: source\n- Verified: 2026-08-28\n"
        )
        report = self.fixture(findings).check()
        self.assertEqual([], report.errors)
        self.assertEqual([], report.warnings)

    def test_agents_file_is_required(self) -> None:
        report = self.fixture("# Findings\n", agents=None).check()
        self.assertTrue(any("AGENTS.md is missing" in error for error in report.errors))

    def test_marker_content_and_order_are_exact(self) -> None:
        bogus = "<!-- memory-read-order: nonsense -->\n"
        report = self.fixture("# Findings\n", agents=bogus).check()
        self.assertTrue(any("malformed or incomplete" in error for error in report.errors))

    def test_claude_file_is_rejected_even_as_a_bridge(self) -> None:
        # AGENTS.md is the only instruction file, so even a working bridge is rejected.
        for claude in ("# Bridge\n\n@AGENTS.md\n", "# Bridge\n\nRead and follow @AGENTS.md. More text.\n"):
            report = self.fixture("# Findings\n", claude=claude).check()
            self.assertTrue(any("CLAUDE.md is present" in error for error in report.errors))

    def test_v3_requires_status_and_limits_words_not_lines(self):
        f = self.fixture("# Findings\n", agents="<!-- memory-read-order: STATUS, decisions -->\n")
        self.assertTrue(f.check().errors)
        status = f.root / "memory/STATUS.md"
        status.write_text("# Status\nReady to resume.\n")
        self.assertEqual([], f.check().errors)
        status.write_text("word " * 301)
        self.assertTrue(any("300 words" in w for w in f.check().warnings))
        status.write_text("")
        self.assertTrue(any("empty" in e for e in f.check().errors))

    def test_v3_warns_on_long_decisions(self):
        f = self.fixture("# Findings\n", agents="<!-- memory-read-order: STATUS, decisions -->\n")
        (f.root / "memory/STATUS.md").write_text("# Status\nReady to resume.\n")
        decisions = f.root / "memory/decisions.md"
        decisions.write_text("# Decisions\n" + "word " * 1400)
        self.assertFalse(any("decisions.md exceeds" in w for w in f.check().warnings))
        decisions.write_text("word " * 1501)
        self.assertTrue(any("1,500 words" in w for w in f.check().warnings))
        self.assertEqual([], f.check().errors)
        decisions.write_text("word " * 2501)
        errors = f.check().errors
        self.assertTrue(any("over 2,500" in e for e in errors))
        self.assertTrue(any("Do not shorten reasons" in e for e in errors))

    def test_conflicting_memory_versions_are_rejected(self):
        f = self.fixture("# Findings\n", agents=MARKER + "<!-- memory-read-order: STATUS, decisions -->\n")
        (f.root / "memory/STATUS.md").write_text("Ready")
        self.assertTrue(any("both legacy and v3" in e for e in f.check().errors))

    def test_dates_reject_trailing_prose(self) -> None:
        findings = (
            "# Findings\n## Findings\n### F-001 - Test [confirmed]\n"
            "- Claim: true\n- Evidence: source\n- Verified: 2026-08-28 verified today\n"
        )
        report = self.fixture(findings).check()
        self.assertTrue(any("is not a YYYY-MM-DD date" in error for error in report.errors))

    def test_retired_entries_require_exact_shape_and_unique_ids(self) -> None:
        malformed = "# Findings\n## Retired\n- F-001 arbitrary words\n"
        report = self.fixture(malformed).check()
        self.assertTrue(any("malformed retired entry" in error for error in report.errors))

        duplicate = (
            "# Findings\n## Retired\n"
            "- F-001 - retired 2026-08-28 - first reason\n"
            "- F-001 - retired 2026-08-28 - second reason\n"
        )
        report = self.fixture(duplicate).check()
        self.assertTrue(any("duplicate retired id F-001" in error for error in report.errors))

        bad_date = "# Findings\n## Retired\n- F-001 - retired 2026-02-30 - reason\n"
        report = self.fixture(bad_date).check()
        self.assertTrue(any("retirement date is not YYYY-MM-DD" in error for error in report.errors))

        future = "# Findings\n## Retired\n- F-001 - retired 2026-08-29 - reason\n"
        report = self.fixture(future).check()
        self.assertTrue(any("retirement date is in the future" in error for error in report.errors))

    def test_zero_id_is_never_valid(self) -> None:
        retired = "# Findings\n## Retired\n- F-000 - retired 2026-08-28 - placeholder\n"
        progress = ["## 2026-08-28 - Test\n- Knowledge triage: retired F-000\n"]
        report = self.fixture(retired, progress).check()
        self.assertTrue(any("malformed retired entry" in error for error in report.errors))
        self.assertTrue(any("malformed triage line" in error for error in report.errors))

    def test_triage_accepts_destination_but_not_ranges(self) -> None:
        destination = ["## 2026-08-28 - Test\n- Knowledge triage: updated SOP; updated skill weekly-report\n"]
        self.assertEqual([], self.fixture("# Findings\n", destination).check().errors)
        ranged = ["## 2026-08-28 - Test\n- Knowledge triage: added F-001 through F-007\n"]
        report = self.fixture("# Findings\n", ranged).check()
        self.assertTrue(any("malformed triage line" in error for error in report.errors))

    def test_scaffold_examples_are_errors(self) -> None:
        findings = (
            "# Findings\n## Findings\n"
            "### F-001 - Short title [confirmed|working|tentative]\n"
            "- Claim:\n- Evidence:\n- Verified: YYYY-MM-DD\n"
        )
        report = self.fixture(findings).check()
        self.assertTrue(any("unfilled scaffold example" in error for error in report.errors))

    def test_empty_findings_warn_only_after_repeated_sessions(self) -> None:
        one = self.fixture("# Findings\n").check()
        self.assertEqual([], one.warnings)

        entries = [
            f"## 2026-08-28 ({index}) - Test\n- Knowledge triage: none\n"
            for index in range(1, 4)
        ]
        repeated = self.fixture("# Findings\n", entries).check()
        self.assertTrue(any("findings.md has no entries" in warning for warning in repeated.warnings))


    def test_open_tasks_and_status_must_cite_existing_files(self):
        f = self.fixture("# Findings\n")
        (f.root / "work/draft").mkdir(parents=True)
        (f.root / "work/draft/kept.html").write_text("x")
        (f.root / "output").mkdir()
        (f.root / "memory/task_plan.md").write_text(
            "# Task Plan\n"
            "- [ ] Owner: review `work/draft/kept.html`.\n"
            "- [ ] Owner: sign `work/draft/moved.html` after registration.\n"
            "- [x] Done with `work/draft/gone.html`.\n"
            "- [ ] Agent: build `output/final_v1.0.html` and upload to `site-bucket/work/v1.1/`.\n"
            "Background note on `work/draft/old.html`.\n"
        )
        (f.root / "memory/STATUS.md").write_text("See [draft](../work/draft/missing.md) and [plan](task_plan.md).\n")
        warnings = [w for w in f.check().warnings if "cites" in w]
        self.assertEqual(2, len(warnings), warnings)
        self.assertTrue(any("work/draft/moved.html" in w for w in warnings))
        self.assertTrue(any("../work/draft/missing.md" in w for w in warnings))
        self.assertEqual([], f.check().errors)

    def v3(self, task_plan: str) -> CheckerFixture:
        f = self.fixture("# Findings\n", agents=V3_MARKER)
        (f.root / "memory/STATUS.md").write_text("# Status\nReady to resume.\n")
        (f.root / "memory/task_plan.md").write_text(task_plan, encoding="utf-8")
        return f

    def test_task_plan_accepts_the_closed_form(self):
        f = self.v3(
            "# Task Plan\n\n"
            "<!-- One line per action. -->\n\n"
            "- [ ] Sam: write to Miriam on WhatsApp, by 2026-09-24. [note](../notes/miriam.md) (2026-08-12)\n"
            "- [ ] Owner and Sam, from January: book the site visits. (2026-06-01)\n"
            "- [ ] Agent with owner: batch 4 of the invitations, by 2026-08-28. (2026-08-27)\n"
        )
        (f.root / "notes").mkdir()
        (f.root / "notes/miriam.md").write_text("x")
        report = f.check()
        self.assertEqual([], report.errors)
        self.assertEqual([], report.warnings)

    def test_task_plan_rejects_malformed_lines_and_prose(self):
        cases = {
            "- [ ] Owner: review the page.\n": "malformed task",                       # no entry date
            "- [ ] Review the page (2026-08-01)\n": "malformed task",                  # no owner
            "- [ ] Owner: review. (2026-02-30)\n": "not a valid YYYY-MM-DD",
            "- [ ] Owner: review. (2026-08-29)\n": "in the future",
            "- [ ] Owner: review, by 2026-13-01. (2026-08-01)\n": "deadline is not a valid",
            "- [ ] Owner: see [a](a.md) and [b](b.md). (2026-08-01)\n": "at most one link",
            "- [ ] Owner: " + "word " * 41 + "(2026-08-01)\n": "over 200",
            "- [ ] " + "A very long title that is not a person at all: do it. (2026-08-01)\n": "who moves first",
            "Background note on the work.\n": "is not a task line",
            "### Subsection\n- [ ] Owner: review. (2026-08-01)\n": "is not a task line",
            "- [ ] Owner: review. (2026-08-01)\n  - detail under the task\n": "is not a task line",
            "- [ ] EXTERNAL-WRITE 2026-08-01, Tracker > Sheet > row: Status = Sent\n": "goes under",
        }
        for body, expected in cases.items():
            errors = self.v3("# Task Plan\n\n" + body).check().errors
            self.assertTrue(any(expected in e for e in errors), (body, errors))

    def test_task_plan_link_target_does_not_count_toward_length(self):
        action = "word " * 38 + "[note](../a/very/long/path/that/would/otherwise/push/the/line/over/the/limit/note.md)"
        f = self.v3(f"# Task Plan\n\n- [ ] Owner: {action} (2026-08-01)\n")
        self.assertFalse(any("over 200" in e for e in f.check().errors))

    def test_task_plan_categories(self):
        ok = self.v3(
            "# Task Plan\n\n## Follow-up\n\n- [ ] Owner: write to A. (2026-08-01)\n\n"
            "## Website\n\n- [ ] Sam: review the page. (2026-08-01)\n"
        ).check()
        self.assertEqual([], ok.errors)
        empty = self.v3("# Task Plan\n\n## Follow-up\n\n## Website\n\n- [ ] Sam: review. (2026-08-01)\n").check()
        self.assertTrue(any("'Follow-up' has no lines" in e for e in empty.errors))
        twice = self.v3(
            "# Task Plan\n\n## Website\n- [ ] Sam: a. (2026-08-01)\n## Website\n- [ ] Sam: b. (2026-08-01)\n"
        ).check()
        self.assertTrue(any("appears twice" in e for e in twice.errors))
        above = self.v3("# Task Plan\n\n- [ ] Owner: a. (2026-08-01)\n\n## Website\n- [ ] Sam: b. (2026-08-01)\n").check()
        self.assertTrue(any("above the first category" in e for e in above.errors))

    def test_task_plan_external_writes_keep_their_own_form(self):
        external = "- [ ] EXTERNAL-WRITE 2026-08-01, Tracker > Sheet > new row: Status = To contact; Note = x\n"
        ok = self.v3(
            "# Task Plan\n\n- [ ] Owner: review. (2026-08-01)\n\n## External writes pending\n\n" + external
        ).check()
        self.assertEqual([], ok.errors)
        self.assertEqual([], ok.warnings)
        mixed = self.v3(
            "# Task Plan\n\n## External writes pending\n\n" + external + "- [ ] Owner: decide. (2026-08-01)\n"
        ).check()
        self.assertTrue(any("only '- [ ] EXTERNAL-WRITE" in e for e in mixed.errors))
        not_last = self.v3(
            "# Task Plan\n\n## External writes pending\n\n" + external + "## Website\n- [ ] Sam: b. (2026-08-01)\n"
        ).check()
        self.assertTrue(any("must be the last section" in e for e in not_last.errors))
        empty = self.v3("# Task Plan\n\n- [ ] Owner: review. (2026-08-01)\n\n## External writes pending\n").check()
        self.assertTrue(any("has no lines" in e for e in empty.errors))

    def test_task_plan_warns_on_ticked_overdue_and_stale_lines(self):
        f = self.v3(
            "# Task Plan\n\n"
            "- [x] Owner: sent the page. (2026-08-20)\n"
            "- [ ] Sam: write to Miriam, by 2026-08-27. (2026-08-12)\n"
            "- [ ] Owner: review the workbook. (2026-07-01)\n"
            "- [ ] Owner, when Dana answers: book the call. (2026-06-01)\n"
            "- [ ] Owner: sign the addendum, by 2027-01-31. (2026-06-01)\n"
            "- [ ] Agent: batch 4. (2026-07-29)\n"
        )
        report = f.check()
        self.assertEqual([], report.errors)
        self.assertEqual(3, len(report.warnings), report.warnings)
        self.assertTrue(any(":3 is ticked" in w for w in report.warnings))
        self.assertTrue(any(":4 is past its deadline" in w for w in report.warnings))
        self.assertTrue(any(":5 has been open since 2026-07-01" in w for w in report.warnings))

    def test_legacy_task_plan_keeps_its_own_grammar(self):
        f = self.fixture("# Findings\n")
        (f.root / "memory/task_plan.md").write_text("# Task Plan\n\nProse.\n- [ ] Undated task.\n")
        self.assertEqual([], f.check().errors)

    def test_v3_open_tasks_must_cite_existing_files(self):
        f = self.v3(
            "# Task Plan\n\n"
            "- [ ] Owner: review the draft. [draft](../work/draft/kept.html) (2026-08-01)\n"
            "- [ ] Owner: sign after registration. [draft](../work/draft/moved.html) (2026-08-01)\n"
        )
        (f.root / "work/draft").mkdir(parents=True)
        (f.root / "work/draft/kept.html").write_text("x")
        warnings = [w for w in f.check().warnings if "cites" in w]
        self.assertEqual(1, len(warnings), warnings)
        self.assertIn("moved.html", warnings[0])


if __name__ == "__main__":
    unittest.main()
