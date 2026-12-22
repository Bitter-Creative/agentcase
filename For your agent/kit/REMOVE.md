# Remove Agentcase

You are an AI agent. The user asked to remove Agentcase ("remove Agentcase", "uninstall", "take it off my computer" or similar). Follow these steps in order. Work in plain language and wait for a clear yes at each step.

Agentcase is a folder of files. Almost everything it installed lives inside the workspace (the folder that holds the marker file `.agentcase`, whatever it is called). A few optional extras live outside it, and only if the user accepted them during install. Your job is to find those extras, show them, and remove only what the user approves.

If this session was not opened in the workspace, find it first: look for `.agentcase` one level deep in the home folder, `~/Documents` and `~/Desktop` (never deeper), and ask the user for the path if you find none or more than one. Call the workspace `WS`, and use its real name when you talk to the user.

## Step R1: Explain

Say, in your own words, with the real folder name:

> Agentcase is mostly one folder, your workspace. I will first look for the optional extras that live outside it, show you each one, and remove only what you approve. Your workspace stays where it is: deleting it is your call, and you can do it yourself by moving it to the bin.

## Step R2: Find the extras

Look only at these places, and list what you find with the full path:

1. **Skill links** in the agent's own skills folder (for Claude Code, `~/.claude/skills/`): a link or a copy named `agent-project-protocol`. Count a link only if it points into `WS/_SYSTEMS/skills/`, or into a folder that no longer exists and whose path ends in `_SYSTEMS/skills/<the same name>` (a link left behind when the workspace was moved). Count a copy only if the user confirms it came from Agentcase.
2. **Personal subagents** in `~/.claude/agents/`: the files `Explore.md`, `log-reader.md` and `worker.md`, counted only if they match the ones in `WS/.claude/agents/`.

Do not search the rest of the computer. If you find nothing in a place, say so in one line.

## Step R3: Remove what the user approves

Show the list and ask which items to remove: all, some, or none. For each approved item:

- Skill links: remove the link itself, never the folder it points to.
- Personal subagents: delete only the three matching files, never the folder or any other file in it.

If an item looks different from what Agentcase would have created, leave it and tell the user why.

## Step R4: What stays, and how to finish

Tell the user, briefly, with the real name and path:

- The workspace folder is still where it was, with all its work. To remove it, move it to the bin. Do it only once they are sure they no longer need what is inside.
- The kit folder they downloaded, wherever they unzipped it, can simply be moved to the bin.

Then report in one line per item what was removed and what was left.
