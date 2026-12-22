#!/usr/bin/env python3
"""Check disposable state in the workspace root and its lightweight outputs."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


FORBIDDEN_ROOT_DIRS = (
    ".browser",
    ".browser-profile",
    ".playwright-cli",
    "playwright-report",
    "test-results",
)
IGNORED_NAMES = {".DS_Store", ".gitkeep"}

def check_tmp(root: Path, errors: list[str], task: str | None = None) -> None:
    """Check one task namespace or all scratch, without following symlinks."""
    if task is not None and (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", task)):
        errors.append("invalid task slug; use letters, digits, underscores or hyphens")
        return
    tmp = root / ".tmp"
    if tmp.is_symlink() or not tmp.is_dir():
        errors.append(".tmp/ is missing, not a directory, or a symlink")
        return
    if task is not None:
        target = tmp / task
        if target.is_symlink():
            errors.append(f".tmp/{task} must not be a symlink")
        elif target.exists() and (
            not target.is_dir() or any(p.name not in IGNORED_NAMES for p in target.iterdir())
        ):
            errors.append(f".tmp/{task} is not empty")
        return
    leftovers = sorted(p.name for p in tmp.iterdir() if p.name not in IGNORED_NAMES)
    if leftovers:
        errors.append(".tmp/ is not empty: " + ", ".join(leftovers[:8]))

def check_workspace(workspace: Path, task: str | None = None) -> list[str]:
    errors: list[str] = []
    for name in FORBIDDEN_ROOT_DIRS:
        if (workspace / name).exists():
            errors.append(f"forbidden tool-state path in workspace root: {name}")

    check_tmp(workspace, errors, task)

    if not (workspace / "_OUTPUTS").is_dir():
        errors.append("workspace root _OUTPUTS/ is missing")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workspace",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="workspace root to check",
    )
    parser.add_argument("--task", help="closing task slug; omit for global closeout")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    errors = check_workspace(workspace, args.task)

    print(f"check_workspace_hygiene: {workspace}")
    if errors:
        for error in errors:
            print(f"  error {error}")
        print(f"\n{len(errors)} error(s).")
        return 1

    print("  ok    no forbidden tool-state directories in workspace root")
    print("  ok    selected temporary scope is clean")
    print("  ok    root _OUTPUTS is available as a lightweight delivery folder")
    print("\n0 error(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
