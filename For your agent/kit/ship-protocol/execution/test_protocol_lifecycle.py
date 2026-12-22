"""Behavioral regression tests for lifecycle, migration and audit defects."""
from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from protocol_files import CANONICAL, FILES, digest
from scaffold_project import scaffold
from protocol_update import update, inspect
from check_consistency import check


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, CANONICAL / 'execution' / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MEMORY = load('memory_checker_new', 'check_memory.template.py')
HYGIENE = load('hygiene_checker_new', 'check_project_hygiene.template.py')
ROOT = load('root_checker_new', 'check_workspace_hygiene.py')


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def new(self, mode='technical'):
        project = self.root / mode
        with contextlib.redirect_stdout(io.StringIO()):
            scaffold(project, mode)
        return project

    def test_source_consistency(self):
        self.assertEqual([], check())

    def test_scaffold_both_modes_without_nested_git(self):
        for mode in ('technical', 'light'):
            project = self.new(mode)
            self.assertFalse((project / '.git').exists())
            self.assertFalse((project / '.gitignore').exists())
            self.assertFalse((project / 'CLAUDE.md').exists())
            ledger = json.loads((project / '.protocol-version.json').read_text())
            self.assertEqual((CANONICAL / 'VERSION').read_text().strip(), ledger['protocol_version'])
            self.assertIn('Execution allowed: no', (project / 'PROJECT.md').read_text())
            self.assertIn('Input JSON schema' if mode == 'technical' else 'Input materials', (project / 'PROJECT.md').read_text())
            self.assertTrue((project / 'work').is_dir())
            self.assertEqual(set(FILES), set(ledger['files']))

    def test_refuse_nonempty_or_nested_target(self):
        target = self.root / 'occupied'
        target.mkdir()
        (target / 'keep.txt').write_text('keep')
        with self.assertRaises(ValueError):
            scaffold(target)
        self.assertEqual('keep', (target / 'keep.txt').read_text())
        (target / 'PROJECT.md').write_text('existing')
        (target / 'memory').mkdir()
        with self.assertRaises(ValueError):
            scaffold(target / 'nested')
        self.assertFalse((target / 'nested').exists())

    @unittest.skipUnless(shutil.which('git'), 'Git is not installed')
    def test_root_repository_tracks_project_text(self):
        # The workspace is one repository: its root .gitignore decides for every project.
        # The rules are checked in a scratch repository, so the workspace itself
        # does not have to be a Git repository yet.
        root = self.root / 'repo'
        root.mkdir()
        subprocess.run(['git', 'init', '-q', str(root)], check=True)
        (root / '.gitignore').write_bytes((CANONICAL.parents[1] / '.gitignore').read_bytes())
        cases = [('AGENTS.md', False), ('memory/STATUS.md', False), ('execution/check_memory.py', False),
                 ('output/recap_v1.0.md', False), ('work/draft/page.html', False),
                 ('02 Client Deck/deck_v1.0.html', False), ('execution/asset.png', True),
                 ('memory/.env', True), ('.tmp/task/log.txt', True)]
        for path, ignored in cases:
            target = f'_PROJECTS/Fixture/{path}'
            code = subprocess.run(['git', '-C', str(root), 'check-ignore', '-q', '--no-index', target]).returncode
            self.assertEqual(ignored, code == 0, path)

    def test_dry_run_does_not_change_files_and_apply_preserves_custom(self):
        project = self.new()
        agents = project / 'AGENTS.md'
        agents.write_text(agents.read_text() + '\nCustom project policy.\n')
        before = {p.relative_to(project): p.read_bytes() for p in project.rglob('*') if p.is_file()}
        with contextlib.redirect_stdout(io.StringIO()):
            update(project)
        self.assertEqual(before, {p.relative_to(project): p.read_bytes() for p in project.rglob('*') if p.is_file()})
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, apply=True)
        self.assertTrue(agents.read_text().endswith('Custom project policy.\n'))
        self.assertIn('AGENTS.md', json.loads((project / '.protocol-version.json').read_text())['unresolved'])

    def test_safe_update_and_explicit_review(self):
        project = self.new()
        target = project / 'execution/check_memory.py'
        target.write_text('# old managed checker\n')
        ledger_path = project / '.protocol-version.json'
        ledger = json.loads(ledger_path.read_text())
        ledger['files']['execution/check_memory.py']['installed_sha256'] = digest(target.read_bytes())
        ledger_path.write_text(json.dumps(ledger))
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, apply=True)
        self.assertEqual((CANONICAL / FILES['execution/check_memory.py']).read_bytes(), target.read_bytes())
        agents = project / 'AGENTS.md'
        agents.write_text(agents.read_text() + '\nReviewed customization.\n')
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, accepted=['AGENTS.md'])
        _, rows = inspect(project)
        self.assertEqual('reviewed', next(status for name, status, _, _ in rows if name == 'AGENTS.md'))

    def test_update_never_touches_live_state(self):
        project = self.new()
        state = project / 'PROJECT.md'
        state.write_text('Actual business specification\n')
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, apply=True)
        self.assertEqual('Actual business specification\n', state.read_text())

    def test_legacy_upgrade_requires_curated_status_and_preserves_decisions(self):
        project = self.new()
        (project / 'memory/STATUS.md').unlink()
        decisions = project / 'memory/decisions.md'
        decisions.write_text('Legacy choices and superseded choices\n')
        agents = project / 'AGENTS.md'
        agents.write_text('<!-- memory-read-order: findings, task_plan, progress, decisions -->\n')
        ledger_path = project / '.protocol-version.json'
        ledger = json.loads(ledger_path.read_text())
        ledger['protocol_version'] = '2.2.0'
        ledger['files'].pop('memory/STATUS.md')
        ledger_path.write_text(json.dumps(ledger))
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, apply=True)
        self.assertFalse((project / 'memory/STATUS.md').exists())
        self.assertEqual('Legacy choices and superseded choices\n', decisions.read_text())
        result = json.loads(ledger_path.read_text())
        self.assertEqual('2.2.0', result['protocol_version'])
        self.assertIn('memory/STATUS.md', result['unresolved'])

    def test_update_rejects_symlink(self):
        project = self.new()
        target = project / 'AGENTS.md'
        target.unlink()
        target.symlink_to(self.root / 'outside')
        with self.assertRaises(ValueError):
            update(project, apply=True)

    def test_task_close_ignores_other_task_and_keeps_work(self):
        project = self.new()
        (project / '.tmp/other').mkdir()
        (project / '.tmp/other/qa.txt').write_text('active')
        (project / 'work/draft.md').write_text('retain')
        rep = HYGIENE.Report()
        HYGIENE.check_project(project, rep, 'mine')
        self.assertEqual([], rep.errors)
        global_rep = HYGIENE.Report()
        HYGIENE.check_project(project, global_rep)
        self.assertTrue(any('not empty' in e for e in global_rep.errors))
        (project / '.tmp/mine').mkdir()
        (project / '.tmp/mine/left.txt').write_text('leftover')
        rep = HYGIENE.Report()
        HYGIENE.check_project(project, rep, 'mine')
        self.assertTrue(any('not empty' in e for e in rep.errors))
        self.assertEqual('retain', (project / 'work/draft.md').read_text())

    def test_root_task_scope_and_invalid_slug(self):
        (self.root / '.tmp').mkdir()
        (self.root / '.tmp/other').mkdir()
        (self.root / '_OUTPUTS').mkdir()
        self.assertEqual([], ROOT.check_workspace(self.root, 'mine'))
        self.assertTrue(ROOT.check_workspace(self.root))
        self.assertTrue(ROOT.check_workspace(self.root, '../outside'))

    def test_project_task_slug_cannot_escape_or_follow_symlink(self):
        project = self.new()
        for slug in ('../outside', '/absolute', 'two/tasks'):
            rep = HYGIENE.Report()
            HYGIENE.check_project(project, rep, slug)
            self.assertTrue(any('invalid task slug' in e for e in rep.errors))
        (project / '.tmp/mine').symlink_to(self.root)
        rep = HYGIENE.Report()
        HYGIENE.check_project(project, rep, 'mine')
        self.assertTrue(any('symlink' in e for e in rep.errors))

    def test_unversioned_project_requires_state_review(self):
        project = self.new()
        (project / '.protocol-version.json').unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, apply=True)
        ledger = json.loads((project / '.protocol-version.json').read_text())
        self.assertIn('PROJECT.md', ledger['unresolved'])
        self.assertEqual('unversioned', ledger['protocol_version'])

    def test_changed_state_template_requires_review(self):
        project = self.new()
        path = project / '.protocol-version.json'
        ledger = json.loads(path.read_text())
        ledger['files']['PROJECT.md']['template_sha256'] = 'old-source'
        path.write_text(json.dumps(ledger))
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, apply=True)
        self.assertIn('PROJECT.md', json.loads(path.read_text())['unresolved'])
        with contextlib.redirect_stdout(io.StringIO()):
            update(project, accepted=['PROJECT.md'])
        self.assertNotIn('PROJECT.md', json.loads(path.read_text())['unresolved'])

    def test_failed_update_preflight_changes_nothing(self):
        project = self.new()
        self.assertFalse((project / 'work/README.md').exists())
        self.assertFalse((project / 'output/README.md').exists())
        self.assertTrue((project / 'output').is_dir())
        (project / 'work').rmdir()
        (project / 'work').symlink_to(self.root)
        ledger = (project / '.protocol-version.json').read_bytes()
        with self.assertRaises(ValueError):
            update(project, apply=True)
        self.assertEqual(ledger, (project / '.protocol-version.json').read_bytes())

    def test_empty_triage_clauses_rejected(self):
        for text in (';;;', ';', 'added F-001;', ';added F-001', 'added F-001;;updated F-002'):
            self.assertFalse(MEMORY.parse_triage(text)[0], text)
        self.assertTrue(MEMORY.parse_triage('added F-001; updated C-001')[0])

    def progress_report(self, body):
        path = self.root / 'progress.md'
        path.write_text('# Progress\n<!-- knowledge-triage-required-from: 2026-01-01 -->\n' + body)
        rep = MEMORY.Report()
        MEMORY.check_progress(path, set(), set(), dt.date(2026, 9, 6), rep)
        return rep

    def test_invalid_date_rejected(self):
        rep = self.progress_report('## 2026-02-30 - Invalid\n- Knowledge triage: none\n')
        self.assertTrue(any('invalid or future' in e for e in rep.errors))

    def test_triage_must_be_last(self):
        rep = self.progress_report('## 2026-09-06 - Event\n- Knowledge triage: none\n- More content\n')
        self.assertTrue(any('last content' in e for e in rep.errors))

    def test_dated_findings_heading_rejected(self):
        path = self.root / 'findings.md'
        path.write_text('# Findings\n## 2026-09-06 - Log entry\n')
        rep = MEMORY.Report()
        MEMORY.check_findings(path, self.root, dt.date(2026, 9, 6), rep)
        self.assertTrue(any('dated log-style' in e for e in rep.errors))


if __name__ == '__main__':
    unittest.main()
