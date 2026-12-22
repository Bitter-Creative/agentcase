# Progress

Log what happened, what was tested, what failed, and what changed.

**This file is a register: append only.** Entries are dated and never rewritten. If a past entry turns out to be wrong, add a new entry that corrects it; do not edit the old one. The correction is itself part of the record.

<!-- knowledge-triage-required-from: YYYY-MM-DD -->

**Every new entry ends with a `Knowledge triage:` line.** It declares whether anything in this entry deserved promotion to `memory/findings.md`, and it is checked mechanically by `execution/check_memory.py`.

```md
- Knowledge triage: none
```

or

```md
- Knowledge triage: updated F-003, C-007; added R-002
```

The grammar is closed, because a check that accepts free text is not a check: the value is either `none`, or one or more clauses of `<verb> <ids>` separated by semicolons. Verbs are `added`, `updated`, `retired`, `promoted`, `confirmed`. Ids are listed individually: **ranges such as `F-001 through F-007` are rejected**, since they cannot be validated and hide what actually changed.

The line is not a formality: it is the moment you ask whether what you just learned will still matter in three months. `none` is a perfectly normal answer for most sessions.

Set the cutoff date above to the day the rule starts applying. Entries dated before it predate the rule and are not checked; without a real date the check does not run at all, and `check_memory.py` treats that as an error rather than letting the rule quietly lapse.

## Work Log

Append dated entries here, ending each with Knowledge triage. Include verification, errors and delivery details within the entry rather than creating parallel undated logs.
