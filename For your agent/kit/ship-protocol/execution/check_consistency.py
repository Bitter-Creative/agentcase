#!/usr/bin/env python3
"""Check policy-bearing sources and required scaffold contracts."""
from pathlib import Path
import re

from protocol_files import CANONICAL, FILES, render


def check() -> list[str]:
    errors = []
    root = CANONICAL.parents[1]
    skill = root / '_SYSTEMS/skills/agent-project-protocol/SKILL.md'
    targets = [CANONICAL / name for name in ['README.md', 'AGENTS.template.md', 'PROJECT.template.md', 'procedures/SOP.template.md']]
    targets += [skill, root / 'AGENTS.md']
    stale = ('git add -A', 'ask whether it is `minor` or `major`', 'same versioned-final manifest rules to `_OUTPUTS/`', 'initializes Git', 'Initialize Git', 'gitignore template', 'PROJECT_RECAP', 'closeout-template', 'versioned recap', 'has not answered is an open task')
    for path in targets:
        text = path.read_text()
        for phrase in stale:
            if phrase in text:
                errors.append(f'{path.name}: stale policy: {phrase}')
    agents = (CANONICAL / 'AGENTS.template.md').read_text()
    for token in ('<!-- memory-read-order: STATUS, decisions -->', '--task', 'work/'):
        if token not in agents:
            errors.append(f'AGENTS.template.md: missing {token}')
    # Claude Code skips AGENTS.md where a CLAUDE.md exists, so the scaffold ships none.
    if 'CLAUDE.md' in FILES or (CANONICAL / 'CLAUDE.template.md').exists():
        errors.append('the scaffold must not ship a CLAUDE.md')
    if (root / 'CLAUDE.md').exists():
        errors.append('the workspace root has a CLAUDE.md, so Claude Code skips the root AGENTS.md; delete it')
    # Closeout writes no recap file: the archived memory is the record.
    if (skill.parent / 'references/closeout-template.md').exists():
        errors.append('stale recap template in the skill')
    # The workspace is one repository: a project .git or .gitignore would hide the project from it.
    if '.gitignore' in FILES or (CANONICAL / 'gitignore.template').exists():
        errors.append('the scaffold must not ship a project .gitignore')
    for mode in ('technical', 'light'):
        files = render(root / '_PROJECTS/ConsistencyFixture', mode, '2026-09-06')
        for name, data in files.items():
            if re.search(rb'\{\{[A-Z_]+\}\}', data):
                errors.append(f'{mode}/{name}: unresolved render placeholder')
        for name in ('execution/check_memory.py', 'execution/check_project_hygiene.py', 'memory/STATUS.md'):
            if name not in files:
                errors.append(f'missing scaffold file: {name}')
    return errors


if __name__ == '__main__':
    errors = check()
    print('\n'.join(errors) if errors else 'Protocol source consistency: OK')
    raise SystemExit(bool(errors))
