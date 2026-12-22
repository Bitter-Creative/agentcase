#!/usr/bin/env python3
"""Inspect protocol drift; explicitly apply only unmodified managed files."""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import os
import tempfile
from pathlib import Path

from protocol_files import CANONICAL, FILES, STATE_FILES, digest, file_record, release, render


def safe_path(project: Path, name: str) -> Path:
    if name not in FILES and name != '.protocol-version.json':
        raise ValueError(f'unknown managed path: {name}')
    path = project / name
    if any(part.is_symlink() for part in [path, *path.parents] if part != project.parent):
        raise ValueError(f'refusing symlink path: {name}')
    return path


def inspect(project: Path):
    project = project.resolve()
    if not project.is_dir():
        raise ValueError('project does not exist')
    ledger_path = safe_path(project, '.protocol-version.json')
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    if not isinstance(ledger, dict) or not isinstance(ledger.get('files', {}), dict):
        raise ValueError('invalid protocol ledger')
    started = ledger.get('started', dt.date.today().isoformat())
    rendered = render(project, ledger.get('mode', 'technical'), started)
    legacy = json.loads((CANONICAL / 'legacy-checksums.json').read_text())
    rows = []
    for name, data in rendered.items():
        path = safe_path(project, name)
        current = path.read_bytes() if path.is_file() else None
        if path.exists() and not path.is_file():
            raise ValueError(f'managed path is not a file: {name}')
        old = ledger.get('files', {}).get(name, {})
        source_hash = digest((CANONICAL / FILES[name]).read_bytes())
        if name in STATE_FILES:
            status = ('live-state' if old.get('template_sha256') == source_hash else 'review-state') if current is not None else 'missing-state'
        elif current == data:
            status = 'exact'
        elif current is None:
            status = 'missing'
        elif old.get('reviewed_customization') and old.get('template_sha256') == source_hash and old.get('installed_sha256') == digest(current):
            status = 'reviewed'
        elif old.get('installed_sha256') == digest(current) and not old.get('reviewed_customization'):
            status = 'updatable'
        elif any(history.get(name) == digest(current) for history in legacy.values()):
            status = 'updatable'
        else:
            status = 'customized' if old else 'untracked'
        rows.append((name, status, current, data))
    return ledger, rows


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.protocol-write-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def update(project: Path, apply: bool = False, diff: bool = False, accepted: list[str] | None = None) -> list:
    if project.is_symlink():
        raise ValueError('project must not be a symlink')
    project = project.resolve()
    accepted = accepted or []
    if any(name not in FILES for name in accepted):
        raise ValueError('--accept-merged requires a known managed file')
    ledger, rows = inspect(project)
    if any(name in accepted and current is None for name, status, current, data in rows):
        raise ValueError('cannot accept a missing file')
    for name, status, current, data in rows:
        print(f'{status:14} {name}')
        if diff and status not in {'exact', 'live-state', 'reviewed'}:
            print(''.join(difflib.unified_diff((current or b'').decode().splitlines(True), data.decode().splitlines(True), fromfile=name, tofile=f'canonical/{name}')))
    if not apply and not accepted:
        return rows
    # Recheck before writes so a stale plan never overwrites a concurrent edit.
    for name, status, current, data in rows:
        path = safe_path(project, name)
        now = path.read_bytes() if path.is_file() else None
        if now != current:
            raise ValueError(f'file changed during planning: {name}')
    if apply:
        for name in ('work', '.tmp'):
            target = project / name
            if target.is_symlink() or (target.exists() and not target.is_dir()):
                raise ValueError(f'{name} must be a real directory')
    files = ledger.setdefault('files', {})
    # Files the protocol no longer manages (the old project .gitignore) leave the ledger;
    # the file itself is never deleted here.
    for name in [n for n in files if n not in FILES]:
        del files[name]
    unresolved = []
    for name, status, current, data in rows:
        if name in accepted:
            files[name] = file_record(name, current, reviewed=True)
        elif apply and status in {'updatable', 'missing'}:
            atomic_write(safe_path(project, name), data)
            files[name] = file_record(name, data)
        elif status == 'exact':
            files[name] = file_record(name, data)
        elif status == 'reviewed':
            pass
        elif status == 'live-state':
            # Do not imply that a populated project document matches a new template.
            pass
        else:
            unresolved.append(name)
    if apply:
        for name in ('work', '.tmp'):
            target = project / name
            if target.is_symlink():
                raise ValueError(f'{name} must not be a symlink')
            target.mkdir(exist_ok=True)
    ledger.setdefault('mode', 'technical')
    ledger.setdefault('started', dt.date.today().isoformat())
    ledger['target_version'] = release()
    ledger['unresolved'] = unresolved
    if not unresolved:
        ledger['protocol_version'] = release()
    else:
        ledger.setdefault('protocol_version', 'unversioned')
    atomic_write(safe_path(project, '.protocol-version.json'), (json.dumps(ledger, indent=2) + '\n').encode())
    print(f'Applied safe changes; unresolved files: {len(unresolved)}. No staging or commits.')
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--diff', action='store_true')
    parser.add_argument('--accept-merged', action='append', default=[])
    args = parser.parse_args()
    try:
        update(args.project, args.apply, args.diff, args.accept_merged)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'Update failed: {exc}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
