#!/usr/bin/env python3
"""check_memory - mechanical checks on a project's memory/ files.

Protocol 3 uses STATUS, decisions, findings and task_plan as state; progress is
the append-only register. Legacy projects retain their declared v2 grammar.

What it can and cannot do
-------------------------
It checks *form*: that entries are well shaped, that IDs referenced actually
exist, that nothing recorded has quietly aged past its review date, that the
bootstrap marker is consistent and no CLAUDE.md hides AGENTS.md, that every
recent progress entry declared its knowledge triage, that every line of a
3.x task_plan is one dated action under an optional category, and that files
cited by open tasks and STATUS still exist where they are cited.

It cannot check *substance*. It has no idea whether an insight deserved
promotion, whether a claim is true, or whether a register was rewritten behind
its back. Append-only is a discipline, not something this script verifies: use
git for that. A green run means the paperwork is in order, not that the memory
is good.

Usage
-----
    python3 execution/check_memory.py                 # from the project root
    python3 execution/check_memory.py --project PATH
    python3 execution/check_memory.py --warn-only     # never exit non-zero
    python3 execution/check_memory.py --quiet         # print nothing when clean

Exit 1 on any ERROR (0 with --warn-only). Warnings never fail.
Standard library only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

# --------------------------------------------------------------------------
# grammar
# --------------------------------------------------------------------------

FINDINGS_MAX_BYTES = 40_000      # a state file this big is a register in disguise
STATUS_MAX_WORDS = 300
DECISIONS_MAX_WORDS = 1_500      # read at every start with STATUS: only choices every task must respect
DECISIONS_HARD_MAX_WORDS = 2_500 # a ceiling kept by moving whole entries out, never by shortening reasons
MEMORY_FILES = ("findings.md", "task_plan.md", "progress.md", "decisions.md")

# entry heading, strictly: "### F-001 - Title" (optionally "[confirmed]" etc.)
ID_NUMBER = r"(?:00[1-9]|0[1-9]\d|[1-9]\d{2})"
ENTRY_HEADING = re.compile(rf"^###[ \t]+([FCR]-{ID_NUMBER})[ \t]+-[ \t]+(.+?)[ \t]*$")
# anything that merely *looks* like one: caught so near misses are not silent
NEAR_HEADING = re.compile(r"^#{1,6}[ \t]+([A-Za-z]-?\d+[A-Za-z0-9]*)\b")
RETIRED_LINE = re.compile(
    rf"^[-*][ \t]+([FCR]-{ID_NUMBER})[ \t]+-[ \t]+retired[ \t]+"
    r"(\d{4}-\d{2}-\d{2})[ \t]+-[ \t]+(.+?)[ \t]*$",
    re.IGNORECASE,
)
RETIRED_NEAR = re.compile(r"^[-*][ \t]+([A-Za-z]-?\d+\S*)\b")
CONFIDENCE = re.compile(r"\[(confirmed|working|tentative)\]\s*$")

# triage: exactly "- Knowledge triage: none", verb + ID list, or verb + destination outside findings
TRIAGE_LINE = re.compile(r"^[ \t]*[-*][ \t]+Knowledge triage:[ \t]*(.*?)[ \t]*$", re.IGNORECASE)
TRIAGE_VERBS = {"added", "updated", "retired", "promoted", "confirmed"}
TRIAGE_ID = re.compile(rf"^[FCR]-{ID_NUMBER}$")

# the cutoff marker, as a whole line, exactly once
CUTOFF_LINE = re.compile(r"^<!--[ \t]*knowledge-triage-required-from:[ \t]*(\S+)[ \t]*-->$")
CUTOFF_LOOSE = re.compile(r"knowledge-triage-required-from")

# progress entry opener: "## 2026-08-27 ..." or "- 2026-08-27 ..." at column 0
PROGRESS_ENTRY = re.compile(r"^(?:#{2,4}[ \t]+|[-*][ \t]+)(\d{4}-\d{2}-\d{2})\b")

FIELD = re.compile(r"^[ \t]*[-*][ \t]*([A-Za-z][A-Za-z ]*?):[ \t]*(.*)$")
FENCE = re.compile(r"^\s*(```|~~~)")

# scaffold example wording: an unfilled entry is not yet an entry
TEMPLATE_TITLE = re.compile(r"Short title|\[confirmed\|working\|tentative\]", re.IGNORECASE)
TEMPLATE_VALUE = re.compile(
    r"^(YYYY-MM-DD|path or URL|Short title|what you come here to find|"
    r"what it applies to, and what it does not)\b",
    re.IGNORECASE,
)

# task_plan (3.x): "- [ ] Who[, when]: action[, by YYYY-MM-DD]. [label](path) (YYYY-MM-DD)"
TASK_LINE = re.compile(r"^- \[( |x)\] ([^,:]+?)(?:, ([^:]+?))?: (.+) \((\d{4}-\d{2}-\d{2})\)$")
TASK_BOX = re.compile(r"^[ \t]*[-*][ \t]+\[[ xX]?\]")
TASK_DEADLINE = re.compile(r"\bby (\d{4}-\d{2}-\d{2})\b")
TASK_CATEGORY = re.compile(r"^## (\S.*?)[ \t]*$")
TASK_COMMENT = re.compile(r"^<!--.*-->$")
TASK_ACTION_MAX = 200            # characters, link target excluded
TASK_WHO_MAX = 40                # a longer first field is a title, not who moves
TASK_STALE_DAYS = 30
# The external-writes section has a fixed form, so an agent can find each write.
EXTERNAL_HEADING = "External writes pending"
EXTERNAL_LINE = re.compile(r"^- \[ \] EXTERNAL-WRITE\b")
TASK_FORM = "'- [ ] Who[, when]: action[, by YYYY-MM-DD]. [label](path) (YYYY-MM-DD)'"

REQUIRED_FIELDS = {
    "F": ("claim", "evidence", "verified"),
    "C": ("constraint", "scope", "evidence", "verified"),
    "R": ("purpose", "target", "checked"),
}
DATE_FIELDS = {"verified", "checked", "review by"}


class Report:
    def __init__(self, quiet: bool = False) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []
        self.quiet = quiet

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)

    def emit(self, header: str) -> int:
        clean = not self.errors and not self.warnings
        if self.quiet and clean:
            return 0
        print(header)
        print()
        if not self.quiet:
            for n in self.notes:
                print(f"  ok    {n}")
        for w in self.warnings:
            print(f"  warn  {w}")
        for e in self.errors:
            print(f"  ERROR {e}")
        print()
        print(f"{len(self.errors)} error(s), {len(self.warnings)} warning(s).")
        return 1 if self.errors else 0


def read_text(path: Path, rep: Report) -> str | None:
    """Read a file, turning every I/O failure into a report entry, never a traceback."""
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        rep.error(f"{path.name} is missing")
    except UnicodeDecodeError as exc:
        rep.error(f"{path.name} is not valid UTF-8 ({exc.reason} at byte {exc.start})")
    except IsADirectoryError:
        rep.error(f"{path.name} is a directory, not a file")
    except OSError as exc:
        rep.error(f"{path.name} could not be read: {exc.strerror or exc}")
    return None


def strip_fences(lines: list[str]) -> list[str]:
    """Blank out fenced code blocks so examples inside them are never parsed as content."""
    out: list[str] = []
    fence: str | None = None
    for line in lines:
        m = FENCE.match(line)
        if m:
            token = m.group(1)
            if fence is None:
                fence = token
            elif line.strip().startswith(fence):
                fence = None
            out.append("")
            continue
        out.append("" if fence else line)
    return out


def iso_date(raw: str):
    value = (raw or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


# --------------------------------------------------------------------------
# findings.md
# --------------------------------------------------------------------------

def check_findings(path: Path, project: Path, today: dt.date, rep: Report):
    """Validate findings.md. Returns (live_ids, retired_ids)."""
    live: set[str] = set()
    retired: set[str] = set()
    text = read_text(path, rep)
    if text is None:
        return live, retired

    size = len(text.encode("utf-8"))
    if size > FINDINGS_MAX_BYTES:
        rep.warn(
            f"{path.name} is {size:,} bytes (over {FINDINGS_MAX_BYTES:,}). "
            "A state file this large is usually a register in disguise: prune it."
        )

    lines = strip_fences(text.splitlines())

    current: str | None = None
    fields: dict[str, set[str]] = {}
    templates: list[str] = []
    in_retired = False

    for i, line in enumerate(lines, start=1):
        if PROGRESS_ENTRY.match(line):
            rep.error(f"{path.name}:{i} dated log-style entry belongs in progress.md")
            current = None
            continue
        if line.startswith("## "):
            in_retired = line.strip().lower().startswith("## retired")
            current = None
            continue

        if in_retired:
            rm = RETIRED_LINE.match(line)
            if rm:
                entry_id, raw_date, reason = rm.groups()
                if entry_id in retired:
                    rep.error(f"{path.name}:{i} duplicate retired id {entry_id}")
                retired.add(entry_id)
                when = iso_date(raw_date)
                if when is None:
                    rep.error(f"{path.name}:{i} {entry_id} retirement date is not YYYY-MM-DD: {raw_date!r}")
                elif when > today:
                    rep.error(f"{path.name}:{i} {entry_id} retirement date is in the future ({when})")
                if not reason.strip() or TEMPLATE_VALUE.match(reason.strip()):
                    rep.error(f"{path.name}:{i} {entry_id} retirement reason is empty or still a placeholder")
            elif RETIRED_NEAR.match(line):
                rep.error(
                    f"{path.name}:{i} malformed retired entry. Use exactly "
                    "'- F-001 - retired YYYY-MM-DD - reason'."
                )
            continue

        m = ENTRY_HEADING.match(line)
        if m:
            entry_id, title = m.group(1), m.group(2)
            if TEMPLATE_TITLE.search(title):
                templates.append(entry_id)
                current = None
                continue
            if entry_id in live:
                rep.error(f"{path.name}:{i} duplicate entry id {entry_id}")
            live.add(entry_id)
            current = entry_id
            fields[entry_id] = set()
            if not CONFIDENCE.search(title) and entry_id[0] in "FC":
                rep.warn(f"{path.name}:{i} {entry_id} has no [confirmed|working|tentative] marker")
            continue

        if line.startswith("#"):
            nm = NEAR_HEADING.match(line)
            if nm and not TEMPLATE_TITLE.search(line):
                rep.error(
                    f"{path.name}:{i} heading {nm.group(1)!r} is not a valid entry. "
                    "Entries are exactly '### F-001 - Title' with a three-digit id at heading level 3."
                )
            current = None
            continue

        # a dated bullet at column 0 is log-shaped and does not belong in a state file
        if PROGRESS_ENTRY.match(line):
            rep.error(
                f"{path.name}:{i} dated log-style entry ({line.strip()[:60]!r}). "
                "findings.md is state, not a register: the event goes in progress.md, "
                "only its durable conclusion belongs here."
            )
            continue

        if current is None:
            continue

        fm = FIELD.match(line)
        if not fm:
            continue
        key = fm.group(1).strip().lower()
        value = fm.group(2).strip()
        fields[current].add(key)

        is_required = key in REQUIRED_FIELDS.get(current[0], ())
        empty = (not value) or TEMPLATE_VALUE.match(value)
        if empty:
            if is_required:
                rep.error(f"{path.name}:{i} {current} required field '{key}' is empty or still a placeholder")
            else:
                rep.warn(f"{path.name}:{i} {current} field '{key}' is empty or still a placeholder")
            continue

        if key in DATE_FIELDS:
            when = iso_date(value)
            if when is None:
                rep.error(f"{path.name}:{i} {current} '{key}' is not a YYYY-MM-DD date: {value!r}")
            elif key in ("verified", "checked") and when > today:
                rep.error(f"{path.name}:{i} {current} '{key}' is in the future ({when})")
            elif key == "review by" and when < today:
                rep.error(
                    f"{path.name}:{i} {current} is past its review date ({when}). "
                    "Re-verify and bump Verified, or retire it."
                )

        if key in ("target", "canonical target"):
            check_target(path, project, i, current, value, rep)

    for entry_id, seen in fields.items():
        missing = [f for f in REQUIRED_FIELDS.get(entry_id[0], ()) if f not in seen]
        if missing:
            rep.error(f"{path.name} {entry_id} is missing required field(s): {', '.join(missing)}")

    clash = live & retired
    if clash:
        rep.error(f"{path.name}: id(s) both live and retired: {', '.join(sorted(clash))}")

    if templates:
        rep.error(
            f"{path.name} still contains {len(templates)} unfilled scaffold example(s) "
            f"({', '.join(templates)}). Replace them with real entries, or delete them."
        )
    if live:
        rep.note(f"{path.name}: {len(live)} entries, {len(retired)} retired, {size:,} bytes")
    return live, retired


def check_target(path: Path, project: Path, line_no: int, entry_id: str, raw: str, rep: Report) -> None:
    value = raw.strip().strip("`")
    md = re.match(r"^\[[^\]]*\]\(([^)]+)\)$", value)   # markdown link
    if md:
        value = md.group(1).strip()
    if value.startswith("<") and value.endswith(">"):
        value = value[1:-1].strip()
    if not value:
        rep.error(f"{path.name}:{line_no} {entry_id} target is empty")
        return

    if value.startswith(("http://", "https://")):
        parsed = urlparse(value)
        if not parsed.netloc or " " in value:
            rep.error(f"{path.name}:{line_no} {entry_id} target URL is malformed: {value!r}")
        return

    local = value.split("#", 1)[0].strip()
    if not local:
        return
    candidate = Path(local)
    resolved = candidate if candidate.is_absolute() else (project / local)
    if not resolved.expanduser().exists():
        rep.error(f"{path.name}:{line_no} {entry_id} target path does not exist: {local!r}")


# --------------------------------------------------------------------------
# progress.md
# --------------------------------------------------------------------------

def parse_triage(value: str) -> tuple[bool, list[str], str]:
    """Return (valid, ids, reason). Grammar: 'none' | verb ID[, ID][; verb ID...]"""
    v = value.strip().rstrip(".")
    if not v:
        return False, [], "the line is empty"
    if v.lower() == "none":
        return True, [], ""
    ids: list[str] = []
    for clause in re.split(r"[;]", v):
        tokens = [t for t in re.split(r"[,\s]+", clause.strip()) if t]
        if not tokens:
            return False, [], "empty triage clause"
        if tokens[0].lower() not in TRIAGE_VERBS:
            return False, [], (
                f"{tokens[0]!r} is not one of {', '.join(sorted(TRIAGE_VERBS))}"
            )
        if not tokens[1:]:
            return False, [], f"clause {clause.strip()!r} names a verb but no id or destination"
        # a clause names either ids or a destination outside findings ("updated SOP"), never both
        if not any(re.match(r"^[FCR]-\d", tok) for tok in tokens[1:]):
            continue
        for tok in tokens[1:]:
            if not TRIAGE_ID.match(tok):
                return False, [], (
                    f"{tok!r} is not an id like F-001. Ranges such as "
                    "'F-001 through F-007' are not accepted: list the ids"
                )
            ids.append(tok)
    return True, ids, ""


def check_progress(path: Path, live: set[str], retired: set[str], today: dt.date, rep: Report) -> None:
    text = read_text(path, rep)
    if text is None:
        return

    lines = strip_fences(text.splitlines())

    markers = [(i, m.group(1)) for i, ln in enumerate(lines, start=1) if (m := CUTOFF_LINE.match(ln.strip()))]
    if not markers:
        loose = [i for i, ln in enumerate(lines, start=1) if CUTOFF_LOOSE.search(ln)]
        if loose:
            rep.error(
                f"{path.name}:{loose[0]} the knowledge-triage cutoff marker is present but malformed or "
                "still a placeholder. It must be its own line, exactly: "
                "<!-- knowledge-triage-required-from: YYYY-MM-DD --> with a real date."
            )
        else:
            rep.error(
                f"{path.name} has no <!-- knowledge-triage-required-from: YYYY-MM-DD --> marker. "
                "Without it the triage rule is not enforced at all."
            )
        return
    if len(markers) > 1:
        rep.error(
            f"{path.name}: {len(markers)} cutoff markers on lines "
            f"{', '.join(str(i) for i, _ in markers)}. There must be exactly one."
        )
        return

    line_no, raw = markers[0]
    cutoff = iso_date(raw)
    if cutoff is None:
        rep.error(f"{path.name}:{line_no} cutoff date is not a valid YYYY-MM-DD date: {raw!r}")
        return
    if cutoff > today:
        rep.error(f"{path.name}:{line_no} cutoff date {cutoff} is in the future, which disables the check")
        return

    for number, line in enumerate(lines, 1):
        match = PROGRESS_ENTRY.match(line)
        if match:
            when = iso_date(match.group(1))
            if when is None or when > today:
                rep.error(f"{path.name}:{number} invalid or future progress date: {match.group(1)}")

    known = live | retired
    entries = split_entries(lines)
    in_scope = [e for e in entries if e[1] >= cutoff]
    ok = 0

    for start, when, body in in_scope:
        hits = [(n, m.group(1)) for n, m in
                ((start + k, TRIAGE_LINE.match(ln)) for k, ln in enumerate(body)) if m]
        if not hits:
            rep.error(f"{path.name}:{start} entry dated {when} has no 'Knowledge triage:' line")
            continue
        if len(hits) > 1:
            rep.error(
                f"{path.name}:{start} entry dated {when} has {len(hits)} 'Knowledge triage:' lines; "
                "there must be exactly one"
            )
            continue
        n, value = hits[0]
        trailing = body[n - start + 1:]
        if any(line.strip() and not line.lstrip().startswith("<!--") for line in trailing):
            rep.error(f"{path.name}:{n} Knowledge triage must be the last content in its entry")
            continue
        valid, ids, reason = parse_triage(value)
        if not valid:
            rep.error(f"{path.name}:{n} malformed triage line: {reason}. Use 'none' or 'added F-001, C-003'")
            continue
        unknown = [i for i in ids if i not in known]
        if unknown:
            rep.error(
                f"{path.name}:{n} triage names {', '.join(unknown)}, which do not exist in findings.md "
                "(neither live nor retired)"
            )
            continue
        ok += 1

    if in_scope and ok == len(in_scope):
        rep.note(f"{path.name}: {len(in_scope)} entries since {cutoff}, all triaged")
        if not live and len(in_scope) >= 3:
            # sessions have happened and nothing was ever promoted: the usual way findings dies
            rep.warn(
                f"findings.md has no entries although {len(in_scope)} session(s) were logged since {cutoff}. "
                "Either nothing durable has been learned, or nobody is promoting."
            )
    elif not in_scope:
        rep.note(f"{path.name}: no entries since the triage cutoff {cutoff}")


def split_entries(lines: list[str]) -> list[tuple[int, dt.date, list[str]]]:
    entries: list[tuple[int, dt.date, list[str]]] = []
    current: tuple[int, dt.date, list[str]] | None = None
    for i, line in enumerate(lines, start=1):
        m = PROGRESS_ENTRY.match(line)
        if m:
            when = iso_date(m.group(1))
            if when is not None:
                if current:
                    entries.append(current)
                current = (i, when, [line])
                continue
        if current and re.match(r"^#{1,4}\s+", line):
            entries.append(current)
            current = None
        if current:
            current[2].append(line)
    if current:
        entries.append(current)
    return entries


# --------------------------------------------------------------------------
# task_plan.md (3.x grammar)
# --------------------------------------------------------------------------

def check_task_plan(path: Path, today: dt.date, rep: Report) -> None:
    """One line per action, under optional categories; external writes last, in their own form.

    Errors: a malformed line, prose, an empty or repeated category, a task outside
    the categories of a file that uses them. Warnings: a ticked line, a passed
    deadline, a line older than TASK_STALE_DAYS with neither condition nor deadline.
    """
    text = read_text(path, rep)
    if text is None:
        return
    name = path.name
    title_seen = False
    category: str | None = None      # current heading, None before the first one
    heading_line = 0
    in_external = False
    external_closed = False
    seen: set[str] = set()
    count_in_category = 0
    uncategorized: list[int] = []
    tasks = external = categories = 0

    def close_category() -> None:
        if category is not None and count_in_category == 0:
            rep.error(f"{name}:{heading_line} category {category!r} has no lines; a heading leaves with its last line")

    for no, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or TASK_COMMENT.match(line.strip()):
            continue
        if line.startswith("# ") and not title_seen:
            title_seen = True
            continue
        heading = TASK_CATEGORY.match(line)
        if heading:
            close_category()
            if in_external:
                external_closed = True
            category, heading_line, count_in_category = heading.group(1), no, 0
            in_external = category == EXTERNAL_HEADING
            if category in seen:
                rep.error(f"{name}:{no} category {category!r} appears twice")
            seen.add(category)
            if external_closed:
                rep.error(f"{name}:{no} '## {EXTERNAL_HEADING}' must be the last section")
                external_closed = False
            if not in_external:
                categories += 1
            continue
        if in_external:
            if EXTERNAL_LINE.match(line):
                count_in_category += 1
                external += 1
            else:
                rep.error(
                    f"{name}:{no} only '- [ ] EXTERNAL-WRITE ...' lines go under '## {EXTERNAL_HEADING}'; "
                    "a task goes in its category, a ruling in the document that owns the choice"
                )
            continue
        if EXTERNAL_LINE.match(line):
            rep.error(f"{name}:{no} an EXTERNAL-WRITE line goes under '## {EXTERNAL_HEADING}', the last section")
            continue
        m = TASK_LINE.match(line)
        if not m:
            if TASK_BOX.match(line):
                rep.error(f"{name}:{no} malformed task. Use exactly {TASK_FORM}")
            else:
                rep.error(
                    f"{name}:{no} is not a task line ({line.strip()[:50]!r}). task_plan holds one line per "
                    "action: status goes to the tracker or note, rules to the SOP, handoffs to a linked "
                    "file, history to progress"
                )
            continue
        done, who, when, action, raw_date = m.groups()
        tasks += 1
        if category is None:
            uncategorized.append(no)
        else:
            count_in_category += 1
        entered = iso_date(raw_date)
        if entered is None:
            rep.error(f"{name}:{no} entry date is not a valid YYYY-MM-DD date: {raw_date!r}")
        elif entered > today:
            rep.error(f"{name}:{no} entry date {entered} is in the future")
        if len(who) > TASK_WHO_MAX:
            rep.error(f"{name}:{no} the line must start with who moves first, in at most {TASK_WHO_MAX} characters")
        if len(LINK_TARGET.findall(action)) > 1:
            rep.error(f"{name}:{no} at most one link per task, to the file that holds the state")
        length = len(re.sub(r"\]\([^)]*\)", "]", action))
        if length > TASK_ACTION_MAX:
            rep.error(
                f"{name}:{no} action is {length} characters (over {TASK_ACTION_MAX}); keep one sentence "
                "and move state and history to the linked file"
            )
        if done == "x":
            rep.warn(f"{name}:{no} is ticked: record the outcome in progress and remove the line")
            continue
        deadline = TASK_DEADLINE.search(action)
        due = iso_date(deadline.group(1)) if deadline else None
        if deadline and due is None:
            rep.error(f"{name}:{no} deadline is not a valid YYYY-MM-DD date: {deadline.group(1)!r}")
        elif due is not None and due < today:
            rep.warn(f"{name}:{no} is past its deadline ({due}): do it, or its owner drops or re-dates it")
        elif entered is not None and not when and not deadline and (today - entered).days > TASK_STALE_DAYS:
            rep.warn(
                f"{name}:{no} has been open since {entered} with neither condition nor deadline: "
                "ask its owner whether it is still to do"
            )
    close_category()
    if categories and uncategorized:
        rep.error(
            f"{name}:{uncategorized[0]} {len(uncategorized)} task(s) sit above the first category; "
            "a file with categories keeps every task under one"
        )
    rep.note(f"{name}: {tasks} task(s) in {categories} categor{'y' if categories == 1 else 'ies'}, {external} external write(s)")


# --------------------------------------------------------------------------
# bootstrap
# --------------------------------------------------------------------------

READ_ORDER_MARKER = re.compile(
    r"<!--\s*memory-read-order:\s*findings\s*,\s*task_plan\s*,\s*progress\s*,\s*decisions\s*-->",
    re.IGNORECASE,
)
V3_READ_ORDER_MARKER = re.compile(r"<!--\s*memory-read-order:\s*STATUS\s*,\s*decisions\s*-->", re.IGNORECASE)
READ_ORDER_LOOSE = re.compile(r"<!--\s*memory-read-order:", re.IGNORECASE)


def is_v3(project: Path) -> bool:
    """True when AGENTS.md declares the 3.x grammar; legacy projects keep their own task_plan."""
    try:
        return bool(V3_READ_ORDER_MARKER.search((project / "AGENTS.md").read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return False


def check_bootstrap(project: Path, rep: Report) -> None:
    """AGENTS.md is the only instruction file and owns the read order.

    Claude Code reads AGENTS.md on its own only where no CLAUDE.md exists, so a
    CLAUDE.md beside it hides the project rules from Claude, silently when its
    import is broken.
    """
    if not (project / "AGENTS.md").exists():
        rep.error("AGENTS.md is missing from the project root")
    if (project / "CLAUDE.md").exists():
        rep.error("CLAUDE.md is present, so Claude Code skips AGENTS.md. Delete it; AGENTS.md is read directly")

    agents = read_text(project / "AGENTS.md", rep) if (project / "AGENTS.md").exists() else None
    if agents is not None:
        if V3_READ_ORDER_MARKER.search(agents):
            status = read_text(project / "memory/STATUS.md", rep)
            if status is not None:
                if not status.strip():
                    rep.error("memory/STATUS.md is empty")
                elif len(status.split()) > STATUS_MAX_WORDS:
                    rep.warn(f"memory/STATUS.md exceeds {STATUS_MAX_WORDS} words; shorten the current-state summary")
            decisions_path = project / "memory/decisions.md"
            decisions = read_text(decisions_path, rep) if decisions_path.exists() else None
            words = len(decisions.split()) if decisions is not None else 0
            if words > DECISIONS_HARD_MAX_WORDS:
                rep.error(
                    f"memory/decisions.md has {words:,} words (over {DECISIONS_HARD_MAX_WORDS:,}); move "
                    "whole entries that bind one area of work to the document that owns it (SOP or topic "
                    "document), with reason and source, or split an autonomous campaign into its own "
                    "project. Do not shorten reasons or drop sources to fit"
                )
            elif words > DECISIONS_MAX_WORDS:
                rep.warn(
                    f"memory/decisions.md exceeds {DECISIONS_MAX_WORDS:,} words; keep only the choices "
                    "every task must respect, and move procedures and single-area choices, with reason "
                    "and source, to the document that owns them"
                )
            if READ_ORDER_MARKER.search(agents):
                rep.error("AGENTS.md declares both legacy and v3 memory read orders")
            rep.note("AGENTS.md: declares the v3 memory-read-order marker")
        elif READ_ORDER_MARKER.search(agents):
            rep.note("AGENTS.md: declares a memory-read-order marker")
        elif READ_ORDER_LOOSE.search(agents):
            rep.error(
                "AGENTS.md has a malformed or incomplete memory-read-order marker. Use exactly "
                "'<!-- memory-read-order: STATUS, decisions -->' (or the legacy marker for an unmigrated project)."
            )
        else:
            rep.error(
                "AGENTS.md has no memory-read-order marker. Add exactly "
                "'<!-- memory-read-order: STATUS, decisions -->' (or the legacy marker for an unmigrated project)."
            )


# --------------------------------------------------------------------------
# pointers from open work
# --------------------------------------------------------------------------

LINK_TARGET = re.compile(r"\]\(([^)\s]+)\)")
CODE_SPAN = re.compile(r"`([^`\n]+)`")
OPEN_TASK = re.compile(r"^[ \t]*[-*][ \t]+\[ \]")


def cited_paths(line: str, base: Path, project: Path) -> list[tuple[str, Path]]:
    """Local files a line points to: markdown links, and code spans whose first
    folder exists in the project. A code span whose first folder is absent is not
    treated as a path, so commands, ids and remote prefixes stay silent. Spans in
    output/ are skipped: an open task often names the final it will produce, and
    finals are never moved."""
    found: list[tuple[str, Path]] = []
    for raw in LINK_TARGET.findall(line):
        target = unquote(raw.split("#", 1)[0])
        if target and not re.match(r"^[a-z][a-z0-9+.-]*:", target, re.IGNORECASE):
            found.append((target, base / target))
    for raw in CODE_SPAN.findall(line):
        value = raw.strip()
        if "/" not in value or any(ch in value for ch in "<>*{}") or value.startswith("/"):
            continue
        first = value.split("/", 1)[0]
        if first and first != "output" and (project / first).is_dir():
            found.append((value, project / value))
    return found


def check_pointers(project: Path, rep: Report) -> None:
    """Warn when an open task or STATUS cites a file that is no longer there.

    Only the files an open task depends on are checked, never whole folders: a
    moved file that nothing open cites produces no warning.
    """
    memory = project / "memory"
    sources = [("task_plan.md", True), ("STATUS.md", False)]
    missing = 0
    for name, open_only in sources:
        path = memory / name
        if not path.is_file():
            continue
        text = read_text(path, rep)
        if text is None:
            continue
        for no, line in enumerate(strip_fences(text.splitlines()), 1):
            if open_only and not OPEN_TASK.match(line):
                continue
            for shown, target in cited_paths(line, memory, project):
                if not target.exists():
                    missing += 1
                    rep.warn(f"{name}:{no} cites {shown!r}, which does not exist; if the file moved, update this pointer")
    if not missing:
        rep.note("open tasks and STATUS cite only existing files")


# --------------------------------------------------------------------------

def valid_date_arg(raw: str) -> dt.date:
    try:
        return dt.date.fromisoformat(raw)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{raw!r} is not a YYYY-MM-DD date")


def main() -> int:
    ap = argparse.ArgumentParser(description="Mechanical checks on project memory/ files.")
    ap.add_argument("--project", default=".", help="project root (default: current directory)")
    ap.add_argument("--warn-only", action="store_true", help="never exit non-zero")
    ap.add_argument("--quiet", action="store_true", help="print nothing when there is nothing wrong")
    ap.add_argument("--today", type=valid_date_arg, default=None, help="override today (YYYY-MM-DD), for testing")
    args = ap.parse_args()

    project = Path(args.project).expanduser().resolve()
    memory = project / "memory"
    today = args.today or dt.date.today()

    if not memory.is_dir():
        print(f"No memory/ directory under {project}", file=sys.stderr)
        return 0 if args.warn_only else 1

    rep = Report(quiet=args.quiet)

    for name in MEMORY_FILES:
        if not (memory / name).exists():
            rep.error(f"memory/{name} is missing: required memory file")

    live, retired = check_findings(memory / "findings.md", project, today, rep)
    check_progress(memory / "progress.md", live, retired, today, rep)
    check_bootstrap(project, rep)
    if is_v3(project) and (memory / "task_plan.md").is_file():
        check_task_plan(memory / "task_plan.md", today, rep)
    check_pointers(project, rep)

    code = rep.emit(f"check_memory: {project}")
    return 0 if args.warn_only else code


if __name__ == "__main__":
    raise SystemExit(main())
