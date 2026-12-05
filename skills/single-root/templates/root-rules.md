<!-- single-root rules: start (chief-of-staff-kit {{KIT_VERSION}}) -->
# {{WORKSPACE_NAME}}: operating rules

This folder is the one home for {{WORKSPACE_PURPOSE}}. Every chat starts here,
in this folder, and reads this file first. This file says where each kind of
work goes and which file, skill or folder holds the detail. It does not hold
the detail itself.

When you are unsure where something goes, use the folder map below. Never
invent a new location and never leave work at the top level: ask.

## Who works here
{{OWNER_BLOCK}}

## The divisions
Where a division has a skill, the skill holds its facts, people, voice and
open work. Load it before you work on that division.

| Division | What it is | Skill | Its folders |
|---|---|---|---|
{{DIVISION_ROWS}}

## Folder map and filing rules
New work goes into the matching folder. A new kind of work gets a new row here
first, then the folder.

| Folder | What goes here, and how it is named | Detail |
|---|---|---|
{{FOLDER_MAP_ROWS}}

The Detail column names the one file to read before working in that folder.
Read it then, not at the start of every chat.

## Things that live outside this folder
| What | Where | Rule |
|---|---|---|
{{OUTSIDE_ROWS}}

## Folders that keep their own rules
These folders are different enough to keep a rules file of their own. Read it
when you work there. Every other folder follows this file.

{{EXCEPTION_ROWS}}

## House rules
{{HOUSE_RULES}}

## Keeping this file current
- This is the one rules file. Change a rule here, once. `CLAUDE.md` beside it
  only passes this file on (the one line `@AGENTS.md`, or a link to this
  file), so every tool reads the same text. Never write rules into `CLAUDE.md`.
- Do not add a rules file to a folder. If a folder needs detail, put it in that
  folder's notes file and name the file in the map.
- When a top-level folder or a division is added, renamed or closed, change its
  row here in the same piece of work.
- Keep this file short enough to read at the start of every chat. When a
  section grows past a screen, move the detail to a notes file or a skill and
  leave one line that points to it.
<!-- single-root rules: end -->
