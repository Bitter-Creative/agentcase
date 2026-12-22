# Findings

**Current project knowledge, with evidence. This file is NOT a chronological log.**

**Update in place.** A discovery is an event and belongs in `memory/progress.md`. What gets promoted here is only the durable result: a claim, a constraint, or a reference that stays useful beyond the session that found it. When something changes, **rewrite the entry**. When it stops being true, **retire it instead of deleting it**. The history is already in `progress.md` and git.

Never append a dated entry to this file. If you find yourself writing "on 2026-01-05 we discovered...", that line belongs in `progress.md`, and only its conclusion belongs here.

## Routing test

Promote something here only if it passes all five:

1. Is it true, or the best available reading, **right now**?
2. Will it still be useful **after this session**?
3. Does it have identifiable evidence or a source?
4. Is it **not** simply an activity we performed? (If it is, it goes in `progress.md`.)
5. Is it **not** a deliberate choice of ours? (If it is, it goes in `decisions.md`.)

## Field rules

- **IDs are stable** (`F-001`, `C-001`, `R-001`), exactly three digits starting at `001`, at heading level 3, and are never reused. The `Knowledge triage:` line in `progress.md` refers to them.
- **Do not delete an entry outright: retire it.** Move the id to `## Retired` with a date and a reason. Old triage lines in `progress.md` keep naming ids that no longer hold, and a plain deletion would turn every one of those references into a permanent error. Retiring keeps the id resolvable while removing the stale claim from the current state.
- **`Verified:` is the date of last verification, not of discovery.** Re-reading an entry and confirming it is still true updates this date.
- **`Review by:` only where the claim is volatile** (prices, rates, external limits, anything a third party controls). Stable structural facts do not need one; adding one to everything makes the whole field noise.
- **`[confirmed]` / `[working]` / `[tentative]`** on the title line. Tentative means we act on it but would not defend it.
- **Evidence points, it does not copy.** Link a file, a path, a tracker, a progress entry. Do not paste datasets here.

## Findings

What we now know to be true about the domain, the market, or the problem.

### F-001 - Short title [confirmed|working|tentative]

- Claim:
- Evidence:
- Verified: YYYY-MM-DD
- Review by: YYYY-MM-DD (only if volatile)

## Constraints

What limits us, whether or not we like it: technical ceilings, legal boundaries, third-party rules, capacity.

### C-001 - Short title [confirmed|working|tentative]

- Constraint:
- Scope: what it applies to, and what it does not
- Evidence:
- Verified: YYYY-MM-DD
- Review by: YYYY-MM-DD (only if volatile)

## References

Canonical pointers: where the live source actually lives.

### R-001 - Short title

- Purpose: what you come here to find
- Target: path or URL
- Checked: YYYY-MM-DD

## Retired

Ids withdrawn from the current state. One line each, so that historical `Knowledge triage:` references stay resolvable. This is the only backward-looking part of the file, and it holds ids, not knowledge.

Format:

```md
- F-001 - retired YYYY-MM-DD - reason, or the id that supersedes it
```
