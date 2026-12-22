"""Canonical scaffold map and rendering, shared by creation and migration."""
from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

CANONICAL = Path(__file__).resolve().parents[1]
FILES = {
    'AGENTS.md': 'AGENTS.template.md',
    'PROJECT.md': 'PROJECT.template.md',
    'procedures/SOP.md': 'procedures/SOP.template.md',
    'memory/STATUS.md': 'memory/STATUS.template.md',
    'memory/findings.md': 'memory/findings.template.md',
    'memory/task_plan.md': 'memory/task_plan.template.md',
    'memory/progress.md': 'memory/progress.template.md',
    'memory/decisions.md': 'memory/decisions.template.md',
    'execution/check_memory.py': 'execution/check_memory.template.py',
    'execution/check_project_hygiene.py': 'execution/check_project_hygiene.template.py',
}
# These are live records after creation, not update targets.
STATE_FILES = {'PROJECT.md', 'procedures/SOP.md'} | {
    name for name in FILES if name.startswith('memory/')
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def release() -> str:
    return (CANONICAL / 'VERSION').read_text().strip()


def render(project: Path, mode: str, started: str) -> dict[str, bytes]:
    dt.date.fromisoformat(started)
    if mode not in {'technical', 'light'}:
        raise ValueError('mode must be technical or light')
    values = {
        '{{PROJECT_ROOT}}': str(project), '{{PROJECT_NAME}}': project.name,
        '{{START_DATE}}': started, '{{MODE}}': mode,
        '{{DATA_CONTRACT}}': (
            'Input JSON schema: pending.\n\nOutput JSON schema: pending.' if mode == 'technical'
            else 'Input materials and constraints: pending.\n\nOutput format and acceptance criteria: pending.'
        ),
    }
    rendered = {}
    for target, source in FILES.items():
        text = (CANONICAL / source).read_text()
        for old, new in values.items():
            text = text.replace(old, new)
        if target == 'memory/findings.md':
            # Instructions and examples remain in the template, never as live findings.
            text = '# Findings\n\n## Findings\n\n## Constraints\n\n## References\n\n## Retired\n'
        elif target == 'memory/progress.md':
            text = f'# Progress\n\n<!-- knowledge-triage-required-from: {started} -->\n'
        elif target == 'memory/decisions.md':
            text = '# Decisions\n\nNo project decisions adopted yet.\n'
        elif target == 'memory/task_plan.md':
            text = text.replace('- [ ] Initialize', '- [x] Initialize').replace('- [ ] Install', '- [x] Install').replace('- [ ] Create work/', '- [x] Create work/')
        elif target == 'PROJECT.md':
            text = text.replace('initialized: no', 'initialized: yes')
        rendered[target] = text.encode()
    return rendered


def file_record(name: str, data: bytes, reviewed: bool = False) -> dict:
    return {'template': FILES[name], 'template_sha256': digest((CANONICAL / FILES[name]).read_bytes()),
            'installed_sha256': digest(data), 'reviewed_customization': reviewed}
