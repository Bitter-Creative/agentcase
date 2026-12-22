# S.H.I.P. Protocol

Protocol release: `VERSION`. Workspace policy owner: the root `AGENTS.md` of the workspace. This README owns lifecycle mechanics and memory grammar. Project templates reference these sources and keep project-specific data separate.

Commands below run from this folder, `_SYSTEMS/ship-protocol/` in the workspace. They need Python 3, nothing else: no packages to install. One test also uses Git when it is installed.

## Artifact routing

`execution/` contains reusable tools. `work/<task-slug>/` contains durable work in progress and review files. `.tmp/<task-slug>/` contains disposable scratch only. Project `output/` holds versioned finals. Root `_OUTPUTS/` has no version requirement. Root has no work/ folder: lightweight drafts remain in .tmp/<task-slug>/ until the task is completed, including across conversations awaiting feedback. Never delete work/ at session close. A handoff is a short file beside the suspended draft (state, open questions, next action); in a project, the task in memory/task_plan.md links it.

## Scope and S.H.I.P.

Extract goal, services, sources, deliverable and house rules from the brief and current context. Ask only missing consequential questions, grouped when useful. Do not repeat answered questions or request duplicate approval for explicitly authorized implementation.

- Scope: record the five fields, acceptance criteria and input/output contract in PROJECT.md. In `technical` mode define machine-readable schemas before business execution. In `light` mode a concrete plain-language contract suffices. Setup and read-only verification may run before the Scope is complete.
- Hook up: verify dependencies before relying on them. A failure blocks dependent work; continue independent authorized work and record the blocker.
- Implement: work in three layers. Procedures (SOPs in procedures/) own stable business rules; judgment (the agent) routes between them and the tools; scripts in execution/ do deterministic work. PROJECT.md owns scope and contracts. Update the SOP when business logic changes.
- Prove: verify the real payload through relevant tests, rendering or inspection. Passing governance checks is not product acceptance. Switch on last: enable an explicitly authorized trigger only after verification; document its command, location, schedule, failure behavior and maintenance owner.
- Fix: read the error, fix, re-run and write the durable lesson into the SOP.

## Create a project

```bash
python3 execution/scaffold_project.py --project "<workspace path>/_PROJECTS/Example" --mode technical
```

Use `--mode light` for editorial/creative projects. The target must be absent or empty. The scaffold renders the templates, adds work/ and .tmp/, installs both checkers, sets a real date, removes live example findings, and writes `.protocol-version.json` with release and per-file hashes. It refuses a project nested in another project, but allows the workspace as parent repository. Unknown business fields stay explicitly pending and execution remains blocked. Scaffold validity does not imply Scope approval.

If Python is not available, create the same structure by hand from the templates in this folder: every `*.template.md` becomes the file without `.template`. The checkers then have to be copied manually as well.

The project gets no `.git` or `.gitignore`. If the workspace uses Git, the workspace is a single repository and a nested repository would be invisible to it. The root `.gitignore` decides for every project. It tracks text (governance, memory, SOPs, tools, drafts, HTML deliverables) and leaves out media, binaries, `.tmp/` and secrets. PROJECT.md must record where finals are backed up and the last successful restore verification before recoverability can be claimed. This protocol does not configure a backup automatically.

## Update an existing project

```bash
python3 execution/protocol_update.py --project /absolute/project
python3 execution/protocol_update.py --project /absolute/project --diff
python3 execution/protocol_update.py --project /absolute/project --apply
```

The default and `--diff` are read-only. The updater shows exact/updatable/customized/untracked status, plus live-state/review-state for populated project documents. `--apply` updates only managed files unchanged since their recorded baseline. It never overwrites customized governance, memory, work or outputs. It never creates or deletes a project `.gitignore`; a leftover one from an older scaffold is removed by hand, because it would hide project files from the root repository. Customized or untracked files require an explicit manual merge based on the shown diff, then `--accept-merged <relative-file>` to record that reviewed baseline. State documents with a changed template or no provenance are review-state and must also be reviewed explicitly; their business content is never replaced automatically. Acceptance does not assert byte-for-byte conformity; the ledger records it as a reviewed customization. No release is claimed fully adopted while any file is unresolved. Missing directories are added only by an explicit apply. Existing artifacts and legacy exceptions are never deleted or silently grandfathered.

This is how the protocol evolves without breaking the projects already running on it: you change the templates here, then update each project deliberately, one at a time. Run project checkers after upgrading and record unresolved differences in task_plan. Use `--project` for each intended target; there is no mass upgrade. `.protocol-version.json` identifies template provenance; retain the per-file ledger in Git.

## Memory grammar

<!-- memory-read-order: STATUS, decisions -->

Read memory/STATUS.md and memory/decisions.md once when starting or resuming project work. Consult PROJECT.md, task_plan.md, findings.md and SOPs only in the parts needed for the task. Search progress.md or memory/archive/ only for a specific historical question; dates, not file position, establish chronology. Reread affected files before writing and preserve concurrent updates.

| File | Owns | Update |
| --- | --- | --- |
| STATUS.md | Current phase, last significant result, blockers, next step | Rewrite when the point of resumption changes; aim for at most 300 words |
| decisions.md | Choices still in force that every task in the project must respect, each with its reason and source | Replace changed choices in place; keep valid older choices; aim for at most 1,500 words, never above 2,500; at the limit move whole entries to the document that owns their area, never shorten a reason |
| task_plan.md | What each of us will do, one line per action: who, when if not now, what | Add a line; remove it once its outcome is in progress; never rewrite it to record state |
| findings.md | Durable evidenced knowledge | Rewrite in place; retire obsolete IDs |
| progress.md | Events, tests, results and changes of decision | Append dated entries; never rewrite history |

STATUS is orientation, not a second task list or decision register. PROJECT.md owns scope, contracts and acceptance criteria; current operational status belongs in STATUS. decisions is read at every start, so it holds only the choices every task in the project must respect, such as scope, positioning, price, tools and people. A choice about how work is done, or one that binds a single area of work (a kind of client, a channel, a deliverable), is written with its reason and source into the document that owns that area (the SOP, or a topic document the SOP or AGENTS.md names) and has no entry in decisions. Record the previous and replacement choice and reason in progress when a decision changes. Update only the files whose information changed; a read-only session requires no memory entry.

Why this split: an agent starting a new session reads two short files and knows where things stand, instead of rereading a growing log end to end. The log still exists, it is just no longer the entry point.

AGENTS.md is the only instruction file, read directly by every agent. A project has no CLAUDE.md, because Claude Code reads AGENTS.md only where no CLAUDE.md exists. The read-order marker belongs in AGENTS.md. There is no hook, reader service or automatic summarization call.

Use one writer per shared state file. Reread before each edit and merge concurrent updates; other tasks send changes to that writer. Reread the end of progress before appending. Ownership is coordination, not an automatic filesystem lock.

Route each update to the source that owns it. An external tracker owns contact status, quotes and next actions; the email service owns drafts and threads. For routine tracker or draft work, a brief progress entry with source references is sufficient. A move of ours that is due also has a task when it meets the entry rule under Task plan, one line per batch of rows, linking the source and repeating none of its state. Update findings only when the durable conclusion changes, and decisions only for an actual choice. Do not copy transaction details, rolling counts or completed-task logs into these state files.

READMEs are optional. Keep one only for necessary usage instructions, technical requirements or source authority that filenames cannot explain and that has no existing owner. Do not inventory folders or duplicate policy, decisions, state or history. Document links resolve relative to the containing file; commands state their working directory. When moving a file, update its live references and verify that the destination is still the authoritative source.

Findings use heading `### F-001 - Title [confirmed]` (or C-001 constraints and R-001 references). F requires Claim, Evidence and Verified; C requires Constraint, Scope, Evidence and Verified; R requires Purpose, Target and Checked. Each field is a line such as `- Claim: ...`, and dates are YYYY-MM-DD. Review by applies only to volatile claims. Stable three-digit IDs are never reused; retire them under `## Retired` using `- F-001 - retired YYYY-MM-DD - reason`.

### Task plan

task_plan answers one question: what each of us must do. One line per action, and the action is the result to reach (the page online), not a step towards it: `- [ ] Who[, when]: action[, by YYYY-MM-DD]. [label](path) (YYYY-MM-DD)`. Who moves first comes first, without commas (`Owner`, `Agent with owner`, `Sam then owner`). When appears only if the task cannot start now (`when the client answers`, `from 2027-01-09`, `not now`). The action is one sentence of at most 200 characters, without history or state. It names the result first and then, when they help whoever does it start, the points already decided. Steps and details never become lines of their own: they stay in this sentence or in the linked file, and only a step that someone else does is that person's line. A deadline is the word `by` and a date, also when the rest is in another language. At most one link, to the file that holds the state. The closing date is the day the line entered and never changes.

From about eight tasks the lines sit under `## Category` headings. A category names the kind of work done in one sitting (follow-ups, first contacts, website), never a client, a person or a state. It is created when three tasks share it, holds only task lines and leaves with its last line. A task has one category, that of the work to do now. `## External writes pending` is the last section and holds only `EXTERNAL-WRITE` lines, one per write that a session without the needed access leaves to the owner's agent; without such writes it does not exist.

A line enters only when the owner, or the teammate who owns the work, asked for it or decided it, or when finishing work they asked for requires it. The second case is the only one the agent decides alone: it writes the line and says in the conversation that it did. Anything else it would do or check it may propose in the conversation, never as a line, and writes it only on a yes. An action that waits for a request (`only if asked`) is not a task. A list is one line that links the list, never one line per name in it. Whoever leaves such work open adds its line, after checking that it is not there. A session given a piece of work finds its line at the start and, at the end, updates the source, writes the outcome in progress and removes the line; an outcome the owner reports in the conversation is closed in the same turn. When the result to reach changes, remove the line and add a new one; while it stays the same, only its details and deadline are updated in place. Only its owner drops or postpones a line. A hand-ticked `[x]` means done, outcome still to record. Everything else has another owner: a contact's status and a wait with no move of ours (the tracker), a rule or a continuous activity (the SOP), a handoff (a linked file), an answered proposal (decisions or the area document), history (progress). The checker rejects malformed lines, prose and empty categories, and warns on a ticked line, a passed deadline and a line open for thirty days with neither condition nor deadline; the number of lines has no cap.

Progress uses dated headings or dated top-level bullets. Each entry ends with exactly one `- Knowledge triage: none` or clauses like `- Knowledge triage: updated F-001; added R-002`, and follow-ups added later to the same entry go above that line; a clause may name a destination outside findings instead of ids, such as `updated SOP`. Allowed verbs: added, updated, retired, promoted, confirmed. No empty clauses or ranges. The cutoff marker must contain a real date. The checker validates form and references, not claim truth or append-only history; committed Git history is needed to inspect historical rewrites. It also warns when an open task in task_plan or a line in STATUS cites a local file that no longer exists; planned finals in output/ are not checked. After moving a file, update only those pointers.

## Verification and close

Run from the project folder:

```bash
python3 execution/check_memory.py
python3 execution/check_project_hygiene.py --task example-task
```

With --task, only that temporary namespace must be empty; other namespaces may remain active. Without --task, all of .tmp/ must be empty for global closeout. Shared output routing and forbidden root artifacts are still checked. Neither checker cleans files. The agent deletes its disposable namespace after completion and preservation of needed evidence; no timer, file age or chat termination triggers cleanup. Root tasks awaiting feedback remain suspended with their drafts retained under .tmp/. Preserve durable evidence and drafts in work/ before deleting only your own scratch. Do not block ordinary work merely because unrelated findings need re-verification; log and resolve check failures before declaring a clean close.

For protocol maintenance, run from this folder `python3 -B -m unittest discover -s execution -p 'test_*.py'`. Tests use temporary fixtures and touch nothing real. Run `python3 execution/check_consistency.py` to verify that the templates, the skill and the root policy still agree. At workspace root use `check_workspace_hygiene.py` with the same --task/global distinction.

## Closeout

Closing a project is the owner's choice. Close one only when the owner asks, and leave a finished project where it is otherwise. Archive a project only when its open follow-ups are recorded in task_plan and unfinished work has a handoff. The archived memory stays the record of the project, so closeout writes no separate recap file.

Move the project whole to `_ARCHIVE/<project> [DELIVERED YYYY-MM-DD]`, `[CLOSED YYYY-MM-DD <outcome>]` or `[PAUSED YYYY-MM-DD]`, update the project root in its AGENTS.md and run both checkers on the archived path. The owner controls the retention of final versions.
