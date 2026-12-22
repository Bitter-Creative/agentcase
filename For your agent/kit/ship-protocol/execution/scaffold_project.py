#!/usr/bin/env python3
"""Create a complete new project; never replace files. The workspace is a single Git
repository, so the project gets no .git or .gitignore of its own."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

from protocol_files import render, release, file_record


def scaffold(project: Path, mode: str = 'technical', started: str | None = None) -> None:
    if project.is_symlink():
        raise ValueError('target must not be a symlink')
    project = project.resolve()
    started = started or dt.date.today().isoformat()
    if dt.date.fromisoformat(started) > dt.date.today():
        raise ValueError('start date must not be in the future')
    if project.exists() and (not project.is_dir() or any(project.iterdir())):
        raise ValueError('target must be absent or empty')
    for parent in project.parents:
        if (parent / 'PROJECT.md').exists() and (parent / 'memory').is_dir():
            raise ValueError('refusing a project nested inside another project')
    rendered = render(project, mode, started)
    project.mkdir(parents=True, exist_ok=True)
    for name, data in rendered.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as handle:
            handle.write(data)
    for name in ('work', 'output', '.tmp'):
        (project / name).mkdir(exist_ok=True)
    ledger = {'protocol_version': release(), 'target_version': release(), 'mode': mode, 'started': started,
              'files': {name: file_record(name, data) for name, data in rendered.items()}}
    (project / '.protocol-version.json').write_text(json.dumps(ledger, indent=2) + '\n')
    for checker in ('check_memory.py', 'check_project_hygiene.py'):
        subprocess.run([sys.executable, '-B', str(project / 'execution' / checker), '--project', str(project)], check=True)
    print(f'Scaffold ready: {project}; protocol {release()}; Scope pending; tracked by the workspace root repository when Git is used.')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--mode', choices=('technical', 'light'), default='technical')
    parser.add_argument('--started')
    args = parser.parse_args()
    try:
        scaffold(args.project, args.mode, args.started)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f'Scaffold failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
