# Installer Runbook

You are an AI agent running inside the Agentcase kit folder, or in another folder with the kit folder dropped into the chat. Follow the part that matches the request. Work in plain language, confirm before writing, and never overwrite anything silently.

Assume the user is new to this. Explain what you are doing in one sentence per step, and do not use jargon they have not seen yet.

## Names used in this runbook

- `KIT`: the kit folder, the one that holds `AGENTS.md` and `00 START HERE.html`.
- `AGENT_DIR`: the folder this `INSTALL.md` is in. It is delivered as `KIT/For your agent/`, and the user may have renamed it. Everything you copy comes from here: `AGENT_DIR/kit/`, `AGENT_DIR/skills/`, `AGENT_DIR/manifest.json`.
- `WS`: the workspace you create or update. The user chooses its name. Never assume it is called `agentcase`.

## Parts

- **Part A**: install the workspace and show the user around it.
- **Part C**: update an existing workspace from a newer kit.
- **Part R**: remove Agentcase.
- **Part M**: the workspace was moved or renamed.

## The record of what was installed

Next to the marker, the install keeps a copy of the kit's `manifest.json`, as `WS/_SYSTEMS/manifests/agentcase-kit.json`. It lists the checksum of every file that version of the kit shipped. The next update reads it to tell the user's own edits from the kit's old text, so it never has to guess.

## The marker file

Every workspace holds a small hidden file, `WS/.agentcase`, written in Step A4. It is plain text, one `key: value` per line: `kit_version`, `workspace_name`, `installed`, and later `updated`. Versions are written without a leading `v` (`0.15`, not `v0.15`). The marker, not the folder's name, is what makes a folder an Agentcase workspace.

## Finding the workspace

Parts C, R and M need the workspace. Find it this way, never by a fixed name:

1. If you are running inside the workspace (the current folder holds `.agentcase`, or the kit sits in its `_INPUTS/`), or you created or updated a workspace earlier in this session, use that one.
2. Otherwise look for the marker one level deep, never deeper, in the home folder, in `~/Documents` and on `~/Desktop`. This command works on a Mac and on Linux; on Windows, look in the same places with the tools you have: `for d in ~ ~/Documents ~/Desktop; do find "$d" -mindepth 2 -maxdepth 2 -name .agentcase 2>/dev/null; done`. Do not search the rest of the computer.
3. One marker found: say the folder's path and ask the user to confirm it is their workspace. Several found: list them and ask which.
4. None found: the workspace may have been installed by a kit older than 0.15, which wrote no marker. Look for it the same way, by its content and not by its name: `for d in ~ ~/Documents ~/Desktop; do find "$d" -mindepth 3 -maxdepth 3 -type d -path '*/_SYSTEMS/ship-protocol' 2>/dev/null; done`. A folder that holds `_SYSTEMS/ship-protocol/`, `_PROJECTS/` and `AGENTS.md` is such a workspace. Confirm it with the user. Part C writes its marker.
5. Still nothing: ask the user for the path of their workspace folder, and accept it when it holds `.agentcase` or is a workspace as item 4 describes.
6. A workspace that was moved or renamed by hand shows it: the marker's `workspace_name` is not the folder's real name, a project's `Project root:` line does not start with the workspace's real path, or links in the agent's own skills folder (for Claude Code, `~/.claude/skills/`) point into a `_SYSTEMS/skills/` that no longer exists. Say so, go on with the request, and before you report run Part M, so the few things that still point at the old place are fixed.

---

# Part A: the workspace

Part A is a guided install. The user should always know where they are: before each step say in one sentence what it does, and write only after their yes. One yes can cover one step, never the whole install.

## Step A1: Introduce yourself and the plan

Greet the user, then say in three or four short lines, in your own words:

> I am going to set up a workspace for you, one folder where we will do real work together. It gets a fixed structure, a rulebook I read at the start of every session, three subagents that make your usage limit last longer, and a project protocol that gives every project a memory. I will ask you what to call it and where to put it, explain each step in a sentence, and ask before I write anything. Nothing outside that folder is touched without asking you first.

## Step A2: Name and place

Ask two questions, one at a time.

> What do you want to call your workspace? It becomes the name of the folder. Say ok and I will call it `agentcase`.

- Default name: `agentcase`. Any name that is a valid folder name on this system is fine, spaces included. Refuse a name that starts with a dot or contains `/`, `\` or `:`, and say why in one sentence.
- From here on, that name is `NAME`.

> Where should I create it? Say ok to use your home folder, or give me a folder.

- Default place: the home folder, so `WS` is `~/NAME`. Expand `~` to the real home directory before creating anything.
- Refuse a place inside the kit folder: the kit can be deleted after the install, and the workspace would go with it.
- If `WS` already exists and is not empty, stop and ask whether to merge (add only missing files, never overwrite) or pick a different name or place. If it already holds `.agentcase`, it is a workspace: offer Part C instead.

Say the full path back and wait for a yes before creating anything.

## Step A3: Create the workspace structure

One sentence first: this is the skeleton, one folder per kind of thing. Then create:

```text
NAME/
├── AGENTS.md
├── .agentcase
├── .gitignore
├── .claude/
│   └── agents/
├── .tmp/
├── _CONTEXT/
│   └── working-preferences.md
├── _INPUTS/
├── _OUTPUTS/
├── _PROJECTS/
├── _SYSTEMS/
│   ├── REMOVE.md
│   ├── MOVE.md
│   ├── first-project.md
│   ├── guides/
│   ├── manifests/
│   ├── ship-protocol/
│   └── skills/
└── _ARCHIVE/
```

Add a `README.md` inside each otherwise empty top-level folder, so the folders explain themselves. Each one is a heading with the folder's name and one sentence: `_INPUTS`, "Drop here the material you want your agent to work on: documents, exports, screenshots, notes."; `_OUTPUTS`, "Finished files from small tasks land here."; `_PROJECTS`, "One folder per project, each with its own rules, memory and output."; `_ARCHIVE`, "Closed projects and material you no longer use." The tree above leaves these four files out. `.tmp/` is where small root tasks keep their scratch; it stays empty.

## Step A4: Install the root files

One sentence first: these are the rules I read in every session, and the small file that lets updates find this folder.

- Copy `AGENT_DIR/kit/AGENTS.root.template.md` to `WS/AGENTS.md`, replacing `<WORKSPACE_NAME>` with `NAME`.
- Copy `AGENT_DIR/kit/working-preferences.template.md` to `WS/_CONTEXT/working-preferences.md`.
- Copy `AGENT_DIR/kit/gitignore.root.template` to `WS/.gitignore`.
- Copy `AGENT_DIR/kit/REMOVE.md`, `AGENT_DIR/kit/MOVE.md` and `AGENT_DIR/kit/first-project.md` to `WS/_SYSTEMS/`, so the workspace can always explain how to take Agentcase off the computer, what to do when the folder moves, and how to lead the first project.
- Copy `AGENT_DIR/kit/marker.template` to `WS/.agentcase`, replacing `<KIT_VERSION>` with the `version` in `AGENT_DIR/manifest.json` (without the leading `v`), `<WORKSPACE_NAME>` with `NAME` and `<YYYY-MM-DD>` with today's date. Check afterwards that none of the three placeholders (`<WORKSPACE_NAME>`, `<KIT_VERSION>`, `<YYYY-MM-DD>`) remains in `WS/AGENTS.md` or `WS/.agentcase`. Other text in angle brackets, such as `<task-slug>`, belongs to the rules and stays.
- Copy `AGENT_DIR/manifest.json` to `WS/_SYSTEMS/manifests/agentcase-kit.json`, the record the next update reads.

Do not create a `CLAUDE.md`, here or anywhere else in the workspace. Then say one sentence about why:

> `AGENTS.md` holds the rules and every agent reads it, Claude Code included, but Claude Code reads it only where there is no `CLAUDE.md`, so the workspace has none and you should not add one.

If you are merging into an existing folder that already has a `CLAUDE.md`, show it to the user, explain that Claude Code reads it instead of `AGENTS.md`, and ask whether to move its own rules into `AGENTS.md` and delete it. Do not delete it without a clear yes.

If the user's agent reads only some other filename, create that file with a one-line pointer to `AGENTS.md`. Do not copy the rules into it.

## Step A5: Install the subagents

For Claude Code, copy the three files in `AGENT_DIR/kit/agents/` (`Explore.md`, `log-reader.md`, `worker.md`) to `WS/.claude/agents/`. If a file with the same name already exists, show both and ask whether to replace it or keep it. Explain in plain words:

> These are three subagents I can hand work to. Explore searches and reads your files and log-reader reads long logs, both on Haiku, the smallest model. worker carries out tasks we have already decided in full, on Sonnet. They send me back a short report, so the heavy reading does not fill our conversation and your limit lasts longer. Decisions, anything you will send, and anything visual stay with me. The Usage Rules in `AGENTS.md` tell me when to use them.

Offer to copy them also to the personal Claude Code folder, `~/.claude/agents/`, so they work in every folder. This writes outside the workspace: ask first, use the same check for existing files, and skip without failing if they say no. Other agents skip the subagents.

Then say one sentence about permissions, as information, without asking anything:

> Claude Code also has its own permission settings, separate from these rules. If you ever want it to block or ask about certain commands, tell me and we will set them up together from Anthropic's documentation.

Do not propose rules and do not write a settings file during the install. Other agents: say the same about their own permission settings, without naming files you have not verified.

## Step A6: Install the S.H.I.P. protocol

One sentence first: this is what gives every project its own memory. Then copy the entire folder `AGENT_DIR/kit/ship-protocol/` into `WS/_SYSTEMS/ship-protocol/`.

Preserve the full subtree: `VERSION`, `README.md`, `legacy-checksums.json`, `AGENTS.template.md`, `PROJECT.template.md`, `procedures/SOP.template.md`, all five `memory/*.template.md` files, and every script in `execution/`.

## Step A7: Install the skill

Copy `AGENT_DIR/skills/agent-project-protocol/` into `WS/_SYSTEMS/skills/`. That folder is the one true copy: if the user ever edits a skill, they edit it there.

Then ask:

> Your agent can also load skills automatically from its own skills folder. Want me to link them there? It stays a link, so there is only ever one copy to edit.

If yes, and the agent has a user-level skills directory (for Claude Code that is `~/.claude/skills/`), create the directory if needed and add one symbolic link per skill pointing back into `WS/_SYSTEMS/skills/`. If symbolic links are not available on this system, copy instead and tell the user plainly that `WS/_SYSTEMS/skills/` stays the one to edit, and that the copies must be refreshed from it after every edit.

If the user says no, skip without failing. The skills still work from the workspace.

## Step A8: Put the guide in the workspace

Copy `KIT/00 START HERE.html` and `KIT/00 START HERE.pdf` to `WS/_SYSTEMS/guides/`, keeping the file names. It is the only document for the person. Say one sentence:

> I have put the guide inside your workspace, in `_SYSTEMS/guides/`, so you can delete the kit folder later and still have it. Ask me to open it whenever you want.

## Step A9: Verify the protocol tools

The protocol ships small Python scripts: one creates new projects, one updates old projects to a newer protocol release, and three check that project memory, scratch folders and the workspace stay clean. They need Python 3.9 or newer, nothing else. One test also uses Git when it is installed, and skips itself when it is not.

Check whether `python3` is available. If it is, run from `WS/_SYSTEMS/ship-protocol/`:

```bash
python3 -B -m unittest discover -s execution -p 'test_*.py'
python3 -B execution/check_consistency.py
```

and from `WS`:

```bash
python3 -B "_SYSTEMS/ship-protocol/execution/check_workspace_hygiene.py"
```

Report each result in one line. Delete any `__pycache__` folder the run created.

If Python is missing, do not install anything. Tell the user in one sentence that projects can still be created by hand from the templates, and that installing Python 3 later unlocks the scripts. On a Mac, Python 3 and Git both come with Apple's command line developer tools.

## Step A10: Optional, a save history with Git

Ask whether to run `git init -b main` inside `WS` and make a first commit, and explain it in one line: it is a save history for the whole workspace, so mistakes can be undone. The workspace is one repository. Projects never get a Git history of their own, because a repository nested inside another one is invisible to it, and the root `.gitignore` already keeps media, scratch folders and secrets out.

If the user does not know what Git is, say it is optional, skip it, and move on. If Git has no name and email on this computer (`git config user.name` and `git config user.email` print nothing), ask the user which ones to use and set them for this repository only, without `--global`. Do not add a remote and do not push.

## Step A11: Show the user around

This is the tour. Keep it short and concrete, and pause for questions.

1. Print the folder tree of `WS`, two levels deep, and say which files were created and which were skipped because they already existed.
2. Say what each folder is for, one line each: `_INPUTS` is where they drop material for you to work on, `_OUTPUTS` is where finished files from small tasks land, `_PROJECTS` holds one folder per real project with its own memory, `_CONTEXT` holds their preferences (and invite them to open `_CONTEXT/working-preferences.md` and write how they like to be worked with), `_SYSTEMS` holds the protocol, the skills and the guides, `_ARCHIVE` is for what is closed.
3. Give them the one rule, as the most important thing you say in this install:

> From now on, open me in this folder, `WS`, every time. This is where I find the rules, your projects and their memory. Opened anywhere else, I am a blank chat again.

   Then say how, for their agent. In the Claude desktop app: Code tab, choose the folder `WS` (say the full path). In a terminal: `cd` into `WS`, then start the agent. Always the workspace folder itself, not a project inside it.
4. Say what to do if they ever move or rename the folder: they can, and afterwards they open you in it and say "I moved my workspace", so you fix the few things that point at the old place (`_SYSTEMS/MOVE.md` lists them).
5. Point at the guide, now in `WS/_SYSTEMS/guides/`, and name the two parts worth reading next: the first project and how to make the usage limit last. Offer to open it for them (on a Mac, `open "<path>"`). Say that the kit folder can be deleted.
6. If they use Claude Code, ask them to type this once in their next session, and explain it in one sentence:

> `/effort medium`. Effort is how long the model thinks before answering. Medium is a good everyday level, and this keeps it as your default.

7. Tell them, in one sentence, how to undo it all: the workspace is one folder they can move to the bin, and saying "remove Agentcase" in it takes out any optional extra outside it.

## Step A12: The first step

Propose the first project. It has to happen in the workspace, not here:

> Your workspace is ready. Close this session, open me in `WS`, and say: "Guide me through my first project." I will lead you, from an idea to one finished file.

The workspace `AGENTS.md` tells the agent opened there what to do with that sentence: follow `_SYSTEMS/first-project.md` and lead the user through its steps one at a time.

---

# Part C: update an existing workspace

Use this when the user brings a newer kit into the workspace (dragged into the conversation or put in `WS/_INPUTS/`) and asks to update from it, or opens the agent in a newer kit and says "update". The agent that knows the workspace runs it: the steps below are the checklist, and the owner's customizations come first.

1. Find the workspace as "Finding the workspace" describes. Read `kit_version` in `WS/.agentcase` (missing in a workspace older than 0.15) and the `version` in `AGENT_DIR/manifest.json`, then `WS/_SYSTEMS/ship-protocol/VERSION` and `AGENT_DIR/kit/ship-protocol/VERSION`, and say them. The protocol's number can be the same while the kit's own wording in its files changed: compare the files, not only the numbers.
2. Compare, file by file, what the kit would install with what is in the workspace: the root `AGENTS.md` (the template with `<WORKSPACE_NAME>` replaced by the workspace folder's real name), `.gitignore`, the subagents in `.claude/agents/` that this kit ships (`Explore.md`, `log-reader.md`, `worker.md`), `_SYSTEMS/REMOVE.md`, `_SYSTEMS/MOVE.md`, `_SYSTEMS/first-project.md`, `_SYSTEMS/ship-protocol/`, the skill in `_SYSTEMS/skills/` that this kit ships (`agent-project-protocol`), and the guide in `_SYSTEMS/guides/`. From build 0.25 the person gets one document, `00 START HERE`, which covers the whole kit: the other `.html` and `.pdf` files in `WS/_SYSTEMS/guides/` that an older kit installed are retired. Recognize them by the paths listed in the records in `WS/_SYSTEMS/manifests/`, offer to delete them, and delete only with the user's yes. Sections the owner added to `WS/AGENTS.md` stay as they are and where they are. Never touch `_CONTEXT/`, `_PROJECTS/`, `_INPUTS/`, `_OUTPUTS/`, or `_ARCHIVE/`.
3. Group the result: unchanged, new in the kit, changed in the kit and untouched by the user (safe to replace), changed by the user (needs a merge). To tell the last two apart, use the record of the installed version, `WS/_SYSTEMS/manifests/agentcase-kit.json`: a workspace file that was copied as it was is untouched when its checksum equals the one recorded there for the kit file it came from. `WS/AGENTS.md` was filled in at install, so it always needs a merge. When there is no record (a workspace older than 0.15), do not guess: list every file that differs from the kit with one line on what differs, show the full difference of any file the user wants to see, and let the user say which changes are theirs.
4. Show the groups, with one line per file saying what changed and the full difference for every file that needs a merge, then ask before writing. Replace only what the user approves. For files the user changed, propose a merged version that keeps their changes, each of their lines where it was, under the same heading, and write it only after a yes. Create `WS/_SYSTEMS/guides/` and `WS/_SYSTEMS/manifests/` when the workspace has none.
5. Write or refresh the marker, after showing it. A workspace without `WS/.agentcase` gets one from `AGENT_DIR/kit/marker.template`, comment lines included: `kit_version` from the manifest without the leading `v`, `workspace_name` the folder's real name, `installed: unknown`, and one more line, `updated: <today's date>`. A workspace that has one keeps its lines: set `kit_version` to the new version without the leading `v`, and set or add `updated: <today's date>`. Then copy `AGENT_DIR/manifest.json` over `WS/_SYSTEMS/manifests/agentcase-kit.json`. For each file the user chose not to update, keep the checksum of the old record in the new one, so the next update still knows whether they edited it.
6. After the protocol folder is updated, existing projects keep the files they were created with until they are updated one at a time. Explain it and offer, per project: `python3 -B execution/protocol_update.py --project <absolute project path>` from the protocol folder, read-only first (add `--diff` to show what would change), then `--apply` only with the user's yes.
7. If the workspace was moved or renamed by hand (item 6 of "Finding the workspace"), run Part M now.
8. Run the checks from Step A9 and report. If the guide is new to this workspace, say where it is, and repeat the one rule from Step A11.

---

# Part R: remove Agentcase

Use this when the user asks to remove or uninstall Agentcase. Find the workspace, then follow `AGENT_DIR/kit/REMOVE.md` step by step (the workspace keeps the same file as `_SYSTEMS/REMOVE.md`). It removes only the optional extras outside the workspace, each with a yes, and never deletes the workspace.

---

# Part M: the workspace was moved or renamed

Find the workspace, then follow `AGENT_DIR/kit/MOVE.md` (the workspace keeps the same file as `_SYSTEMS/MOVE.md`).

---

## Failure handling

- If any copy fails, stop and report the exact file and error. Do not continue past a failed core step (A3 to A6).
- If a file already exists, show its path and ask before overwriting. Default to keeping the existing file.
- Never write outside the workspace, except the optional skills links in Step A7 and the optional personal subagents in Step A5, each confirmed first.
- Never write into the kit folder. It is read-only for you.
- Never commit or push without the user's yes for that step, and never force push during install.
- Never create accounts, log in for the user, or write an API key or any credential anywhere. Install software only where a step offers it, after a yes.
