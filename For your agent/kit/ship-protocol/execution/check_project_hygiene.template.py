#!/usr/bin/env python3
"""Check project scratch and output names; the filesystem is the only output record."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FORBIDDEN_ROOT_DIRS = {
    ".browser",
    ".browser-profile",
    ".playwright-cli",
    "playwright-report",
    "test-results",
}
FORBIDDEN_OUTPUT_NAMES = {
    ".playwright-cli",
    ".tmp",
    "browser-profile",
    "playwright",
    "qa",
    "screenshots",
    "test-results",
}
IGNORED_NAMES = {".DS_Store", ".gitkeep"}
VERSIONED_NAME = re.compile(
    r"^(?P<stem>.+)_v(?P<major>[1-9]\d*)\.(?P<minor>0|[1-9]\d*)(?P<suffix>(?:\.[^/]+)?)$"
)
NONFINAL_TOKENS = {"draft", "preview", "proof", "qa", "review", "reviewready", "temp", "tmp"}


class Report:
    def __init__(self, quiet: bool = False) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []
        self.quiet = quiet

    def emit(self, project: Path, warn_only: bool) -> int:
        clean = not self.errors and not self.warnings
        if self.quiet and clean:
            return 0
        print(f"check_project_hygiene: {project}")
        print()
        if not self.quiet:
            for note in self.notes:
                print(f"  ok    {note}")
        for warning in self.warnings:
            print(f"  warn  {warning}")
        for error in self.errors:
            print(f"  ERROR {error}")
        print()
        print(f"{len(self.errors)} error(s), {len(self.warnings)} warning(s).")
        return 0 if warn_only else (1 if self.errors else 0)


def parse_version(name: str) -> tuple[str, int, int, str] | None:
    match = VERSIONED_NAME.fullmatch(name.rstrip("/"))
    if not match:
        return None
    return (
        match.group("stem"),
        int(match.group("major")),
        int(match.group("minor")),
        match.group("suffix"),
    )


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


def check_output(output: Path, rep: Report) -> None:
    entries = sorted(p.name for p in output.iterdir() if p.name not in IGNORED_NAMES | {"README.md"})
    technical = [name for name in entries if name.lower() in FORBIDDEN_OUTPUT_NAMES]
    nonfinal = [
        name for name in entries
        if name not in technical
        and ((v := parse_version(name)) is None or set(re.split(r"[^a-z0-9]+", v[0].lower())) & NONFINAL_TOKENS)
    ]
    if technical:
        rep.errors.append("technical artifacts in output/: " + ", ".join(technical))
    if nonfinal:
        rep.warnings.append("output names not final _vMAJOR.MINOR: " + ", ".join(nonfinal))
    if not (technical or nonfinal):
        rep.notes.append(f"output/ holds {len(entries)} final(s)")


def check_project(project: Path, rep: Report, task: str | None = None) -> None:
    if not project.is_dir():
        rep.errors.append("project path is not a directory")
        return

    forbidden = sorted(name for name in FORBIDDEN_ROOT_DIRS if (project / name).is_dir())
    if forbidden:
        rep.errors.append("tool-state directories in project root: " + ", ".join(forbidden))
    else:
        rep.notes.append("no forbidden tool-state directories in project root")

    check_tmp(project, rep.errors, task)

    output = project / "output"
    if not output.is_dir():
        rep.errors.append("output/ is missing or not a directory")
        return
    check_output(output, rep)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--task", help="closing task slug; omit for global closeout")
    parser.add_argument("--warn-only", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    project = args.project.expanduser().resolve()
    report = Report(quiet=args.quiet)
    check_project(project, report, args.task)
    return report.emit(project, args.warn_only)


if __name__ == "__main__":
    sys.exit(main())
