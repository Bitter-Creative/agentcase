---
name: agent-project-protocol
description: Set up or run a structured project in the Agentcase workspace using the S.H.I.P. protocol (Scope, Hook up, Implement, Prove). Use when the user asks to create, structure or run a project, system, automation, workflow, recurring process, content engine or data pipeline, mentions S.H.I.P., or asks to update a project to the current protocol or close a project.
---

# agent-project-protocol

Use for structured projects in the workspace, systems, recurring workflows and project closeout. For an audit, inspect only; do not scaffold unless implementation is requested.

## Sources and precedence

Read the workspace root `AGENTS.md` first (the workspace is the folder that holds `_PROJECTS/` and the marker file `.agentcase`, whatever it is called). It owns workspace policy and artifact routing. Then read `_SYSTEMS/ship-protocol/README.md` there, which owns protocol mechanics and memory grammar. Use its templates and tools; do not invent a second instruction file or procedure here. If the workspace root is not where you expect, ask the user for it once.

## Resolve the target

Use the project the user names. New projects belong in `_PROJECTS/<name>` at the workspace root. Ask for a location only if it cannot be inferred. Never scaffold into an ambiguous or nonempty directory. Existing project work begins with its AGENTS.md: read memory/STATUS.md and memory/decisions.md first, then only task-relevant sources.

## Start or resume

1. Extract the five Scope fields (goal, services, sources, deliverable, house rules) from the brief and context. Ask only missing consequential questions, grouped when useful. A complete implementation request is sufficient authorization for that scope. Use `technical` mode for systems with schemas and `light` for editorial or creative work with a plain-language contract.
2. For a new project, run from the protocol folder `python3 execution/scaffold_project.py --project <absolute-path> --mode technical|light`. It renders all templates without creating a `.git`, `.gitignore` or `CLAUDE.md` (the workspace root repository, when there is one, tracks the project), records protocol hashes, sets a real triage date, and validates the scaffold. Business execution remains blocked until the Scope and input/output contract are filled. If Python is missing, follow the README's manual fallback and tell the user.
3. For an existing project, run `python3 execution/protocol_update.py --project <absolute-path>` from the protocol folder to inspect drift. Follow the README's selective update procedure; never bulk-copy over customizations.
4. Follow S.H.I.P. as defined in the protocol README. `procedures/` holds SOPs, `execution/` holds tools, `work/` holds persistent drafts, `.tmp/<task-slug>/` holds disposable files, and `output/` holds versioned finals. Root `_OUTPUTS/` remains lightweight under root policy.
5. Update only changed memory under the project's declared grammar. Before shared state writes, reread and coordinate a single writer; preserve other tasks' updates.
6. Verify the actual payload, then run `python3 execution/check_memory.py` and `python3 execution/check_project_hygiene.py --task <task-slug>` from the project folder. Global cleanup belongs to project closeout, not each task.

## Closeout

Close a project only when the user asks, following the Closeout section of the protocol README. Closeout writes no recap file, because the archived memory is the record of the project. Keep unresolved drafts in work/ with a handoff note.
