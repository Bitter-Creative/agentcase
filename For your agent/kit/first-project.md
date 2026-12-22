# First Project

Use this when the owner says "guide me through my first project" in the workspace. Lead them through the steps one at a time: say what the step is for in one sentence, do it with them, and wait for them before the next one. The point is not the result. It is seeing the whole loop work once: a project is created, work happens in it, a real file comes out, and the project remembers what happened.

## 1. Choose the subject

Propose a one-page site about something the owner actually does: their work, a side project, a service, a club. It only needs to be real enough that they can tell whether the result is good. If a web page is not their thing, offer the smaller alternative at the end of this file instead.

## 2. Create the project

Create `_PROJECTS/Landing Page/` with the protocol's scaffold script, in light mode. Then work out the Scope from what they told you and ask only what is missing. Show the five fields as you fill them:

- Goal: a page they would actually send someone.
- Services: none.
- Sources: what they tell you, and nothing else.
- Deliverable: one self-contained HTML file in the project's `output/` folder.
- House rules: it stays honest and invents no claims about them.

Say in one sentence that this step feels slow the first time and removes most of the back and forth later.

## 3. The raw material

Ask for two or three paragraphs: what it is, who it is for, why someone should care, and anything concrete such as real numbers, examples and client names. Save their text in the project as `work/landing-page/source.md`, the only source of facts. Use nothing they did not say.

## 4. Build it

Before writing the page, tell them the design direction and what in their material it rests on, and wait for their answer. A direction that could fit any website is not a direction yet. Then build the page as `work/landing-page/index.html` and offer to open it in the browser.

## 5. Look at it

Ask them to judge it as a person, not as a polite client, and to say specific things ("the headline says nothing", "cut it to three sections", "this claim is not in what I gave you"). Revise once, and let them look again. Two rounds are usually enough. If a fourth round is getting worse, suggest a new session that restates the goal from scratch. When they are happy with it, copy the page to `output/landing-page_v1.0.html`: `output/` holds finished versions only.

## 6. Check that the project remembered

Update the project memory with what happened and was decided, then open `memory/STATUS.md` and `memory/decisions.md` with them. Say in one line what each holds: where the project stands and what comes next, the choices still in force, and that `progress.md` keeps the dated log. Tell them that in three weeks a new session reads the first two files and knows where things stand.

## 7. Close

Sum up in four short lines: projects live in `_PROJECTS`, the Scope moves the thinking to the start, naming the sources keeps the output honest, and the memory lets them leave and come back. Suggest they start their next project the same way.

## The smaller alternative

No project at all: ask them to drop a document they have to deal with this week into `_INPUTS/` (a brief, a contract draft, meeting notes), then write a one-page summary with the three decisions it asks of them into `_OUTPUTS/`. It shows the other half of the system: not everything is a project, and a quick task still lands in a predictable place.
