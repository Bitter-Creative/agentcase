# The Workspace Was Moved Or Renamed

You are an AI agent. The user said that their workspace was moved or renamed, or is about to be ("I moved my workspace", "I renamed the folder"). A few things, inside the folder and outside it, still point at the old path or the old name. Find them, show each one, and fix only what the user approves. Work in plain language.

The workspace is the folder that holds the marker file `.agentcase`. Call its current path `WS` and its old path `OLD`. If the user has not moved it yet, let them move or rename the folder themselves (or do it with their yes, when nothing else has it open), then ask them to open a new session in the new place and say "I moved my workspace": a session cannot follow its own folder while it moves.

## Step M1: Establish the two paths

1. `WS` is the folder this session was opened in. Check that it holds `.agentcase`. If it does not, find the workspace by looking for `.agentcase` one level deep in the home folder, `~/Documents` and `~/Desktop`, and ask the user if you find none or more than one.
2. `OLD`: read it from what still points at the old place, before asking. A project's `AGENTS.md` in `WS/_PROJECTS/*/` has a line `Project root:` with the project's old absolute path; a link in the agent's own skills folder (for Claude Code, `~/.claude/skills/`) that points into a missing `_SYSTEMS/skills/` holds the old path too. If neither exists, ask the user where the folder was and what it was called. An update may already have fixed part of this: in the steps below, skip without comment whatever already holds the right value.

## Step M2: Fix what is inside the workspace

Show each change, then write it after a yes:

1. `WS/.agentcase`: set `workspace_name` to the folder's real name. The workspace's name is its folder's name, so when the folder was only moved this line is already right.
2. `WS/AGENTS.md`: the name in the sentence "The owner calls it ..." of the first paragraph.
3. Each project's `AGENTS.md` in `WS/_PROJECTS/*/`, and in any closed project under `WS/_ARCHIVE/`: the line `Project root:` holds the project's old absolute path. Replace it with the new one. Tell the user that the next protocol update may list these files as edited and ask before touching them, which is expected.

## Step M3: Fix what is outside the workspace

Look only at these places. Skip without comment what was never installed.

1. **Skill links** in the agent's own skills folder (for Claude Code, `~/.claude/skills/`): links that point into `OLD/_SYSTEMS/skills/`. Recreate each one to point into `WS/_SYSTEMS/skills/`.
2. **Claude Code's trust and local settings**: tell the user that the app will ask once more whether they trust the folder in its new place, and that this is normal. `WS/.claude/settings.local.json` travels with the folder and needs no change when only the workspace moved.
3. **Git**: the history travels with the folder. Nothing to do.

## Step M4: Verify and report

1. If Python is available, run from `WS`: `python3 -B "_SYSTEMS/ship-protocol/execution/check_workspace_hygiene.py"`. Delete any `__pycache__` folder the run created.
2. Check that every link in the agent's skills folder that belongs to this workspace resolves.
3. Report in one line per item what was changed and what was left, and remind the user of the one rule: open the agent in the workspace folder, in its new place.
