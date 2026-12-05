---
name: single-root
description: Set up a workspace that is run from one folder, with one root rules file that routes every kind of work to its folder, skill or notes file. Finds every per-folder rules file (AGENTS.md, CLAUDE.md, index files and the like), asks where the user's files live, backs every rules file up into one JSON file with a tested restore, writes the root file, moves each old rule to its new home with a rule map, then retires the old files. Use when the user starts every chat in one folder, has rules files scattered through subfolders, asks for a single AGENTS.md, a folder map or filing rules, or picks the single-root option while installing or updating the crew.
---

# Single root: one folder, one rules file

Some people start every chat in the same folder and keep all their work under
it. For them one rules file at the root is enough. It answers "where does this
go?" and names the file, skill or folder that holds the detail. It does not
hold the detail.

The usual starting point is the opposite: a rules file in every folder, often
hundreds, most of them copies. A chat started at the root reads the root file
at the start. A rules file deeper down is read only if the tool happens to work
in that folder, and tools differ on when. So the rules that load depend on
where the work wanders, and nobody dares delete the files because there is no
easy way back.

This skill makes the way back first, then does the move.

**Scope.** This skill owns the rules files and the folder map. It does not move,
rename or delete the user's work files, and it does not set up memory, a
database or a task board.

**One yes, then it runs.** Steps 1 to 3 only read and ask. Step 4 shows one
plan. Nothing is written before the user's yes. When this skill runs inside
`install-crew`, its questions join that interview and its plan joins that plan,
so the user still answers once.

## Files in this skill

- `scripts/rules_backup.py`: `scan`, `backup`, `verify`, `retire`, `restore`.
  Standard-library Python, no model calls. Run it; do not rewrite its work by hand.
- `templates/root-rules.md`: the root rules section.
- `templates/CLAUDE.md`: one line, `@AGENTS.md`.

Below, `<script>` means the full path to `scripts/rules_backup.py` in this skill.

## Step 1 — Find the root and scan it

Propose the folder the session started in as the root and confirm it in Step 3.
Then scan it. The scan only reads:

```bash
python3 <script> scan "<root>"
python3 <script> scan "<root>" --json    # every group and path
```

It reports how many rules files exist, how many different texts they hold
(identical copies are grouped, so several hundred files are often a handful of
texts), the count for each top-level folder, and any nested git repository. A
nested repository is left alone: its rules belong to the code in it.

**An unfinished move.** Before anything else, look for a
`rules-backup-*/PROGRESS.md` under the root that does not say "Finished". If
one exists, read it and continue from its next unticked step with that backup.
Never take a second backup over a half-moved tree: it would hold the half-moved
state, not the original.

List the root's top-level folders too. Read the root's own rules files and one
file from each group of identical copies. Do not read every copy.

## Step 2 — Draft before you ask

From the folder names, the existing rules files and any installed division
skills, draft:

- the folder map: one row for each top-level folder, with what goes there, and
  a row for any subfolder that has a filing rule of its own, written as
  `parent/child`;
- who works in the folder, and which division each folder belongs to;
- which folders look different enough to keep their own rules (their own tool
  setup, a shared team folder, a client's own conventions);
- the names the user gives rules files. If rules files point at index or
  instruction files with other names, those names are part of the system.

## Step 3 — Ask where the files are

Confirm the draft and ask only for the gaps, in one message. Prefer multiple
choice. Never guess a location: a wrong row in the map misfiles work for months.

1. **The root.** "Is `<root>` the folder you start every chat in?" If they
   start in several, this option does not fit: say so and stop.
2. **Who works here.** The owner's name and role, and anyone else who works in
   the folder. This fills "Who works here" in the root file.
3. **What kind of folder it is.** On this computer only, a synced folder (name
   the service) or a network share. And is it a git repository? Project skills
   and agents load reliably only inside one (see the non-git caveat in
   `install-crew/references/rendering-claude-code.md` §2).
4. **The map.** Show the drafted rows. For each folder you could not place:
   "What goes in `<folder>`?" Then ask where new work of each kind should land
   for the kinds they named: invoices and receipts, contracts, client work,
   content, decks, notes.
5. **Work that lives elsewhere.** Code repositories, a second drive, a cloud
   store, a downloads folder that things arrive in. Each gets a row in "Things
   that live outside this folder".
6. **Divisions.** Which company, team or client book each folder belongs to.
   A person who runs several companies from one root gets one division skill
   for each, not one folder tree of rules for each.
7. **Other names for rules files.** "Besides the files I found, do you keep
   instructions in files with another name, such as an index file?" Add each
   with `--name` and scan again. A file found this way is backed up and
   retired like any rules file. If the user still wants one as a document, keep
   it (item 8).
8. **Exceptions.** "Which folders or files must keep their own rules?"
   Default: none. A nested repository is left alone and needs no answer. If
   one of them holds documents and not code, ask whether its rules files should
   move too, and if so add `--include-repos` to the scan and the backup.
9. **Who else opens the folder.** Other machines, other people, other tools.
   A folder another person relies on keeps its file until they agree.

## Step 4 — One plan, one yes

Show all of this in one message:

- the scan result: files, different texts, the count for each top-level folder;
- the backup folder and the one command that restores everything. Choose the
  folder now, `<root>/rules-backup-<YYYYMMDD-HHMMSS>`, and pass it to `backup`
  with `--out` in Step 5, so the plan shows the real path;
- the full draft of the root rules section, with every gap marked "to fill";
- where each old text goes, as a short table: one row for each different text,
  with how many files share it and its destination (see Step 6);
- the folders that keep their own rules;
- how many files will be retired, by name pattern, so the user sees that index
  files and the like go too. The root's own files, the kept folders and nested
  repositories are never retired;
- what happens to an existing root `AGENTS.md` and `CLAUDE.md` (Step 6);
- the notes-file name (default `NOTES.md`; choose another if the folders
  already use that name);
- every old rule that forbids something irreversible (sending, paying,
  publishing, deleting). If a crew is installed, propose a hook gate for each
  one no hook covers, with the exact hooks block
  (`install-crew/references/rendering-claude-code.md` §6). If no crew is
  installed, say that it stays a written rule in its new home (Step 6) and
  that nothing enforces it.

Ask once: **"Reply yes to run all of it, or change anything first."**

## Step 5 — Back up

1. **Back up.** Use the same `--name` values as the scan and the folder the
   plan named:
   ```bash
   python3 <script> backup "<root>" --out "<backup>" [--name <pattern> ...]
   ```
   This writes `rules-backup.json` (every file's text, checksum and
   permissions), a `RESTORE.md` with the exact commands, a copy of the script
   so a restore works without this kit, and a `.gitignore`, because the backup
   holds private rule text. The command reads its own output back and compares
   every copy with the file on disk. Success is exit code 0 and the line
   "Checked: every copy matches the file on disk." Anything else: stop and tell
   the user. Do not write or retire anything.
2. **Progress file.** Write `PROGRESS.md` in the backup folder with the
   approved plan as a checklist, and tick each step as it finishes, so an
   interrupted run continues from there (Step 1).

The backup folder is not work and gets no row in the folder map. Name it in the
report.

## Step 6 — Route every old rule, then write the root file

Work through the different texts, not the files. Take one top-level folder at a
time and tick it in `PROGRESS.md`. The root's own `AGENTS.md` and `CLAUDE.md`
are old texts like any other: route their lines too. Rules files in the root's
dot folders (such as `.cursor/rules/`) stay on disk, because their tool reads
them there. List them under "Folders that keep their own rules", and if one of
their lines holds everywhere, make sure the house rules say it too.

Every line of an old rules file that carries a rule, a fact, a check or a step
goes to one of these. A heading or a blank line carries nothing and needs no
home.

| The line is | It goes to |
|---|---|
| What belongs in one folder, how files there are named or versioned | That folder's row in the folder map. A subfolder with a rule of its own gets its own row, `parent/child` |
| A fact about a division that holds wherever the work happens (who the people are, how it sounds, what is open) | That division's skill: `facts.md`, `people.md`, `voice.md` or `open-work.md`. If the division has no skill, a line or two goes in "The divisions" or "Who works here" in the root file, and anything longer goes in a notes file in the division's main folder |
| Detail that matters only while working inside one folder (one client's contacts, billing details, a checklist) | A notes file in that same folder. Name it in the Detail column of the nearest map row. For many folders of one kind, the parent's row says once: "a customer folder may hold a `NOTES.md`; if it does, read it before working for that customer" |
| A rule that holds everywhere, or in several unrelated folders (spelling, versioning, what never happens without a yes) | "House rules" in the root file, once |
| How to do a kind of work (build a deck, write an invoice) | The matching craft skill, or a one-line pointer to the tool the user already has |
| Rules for a folder that keeps its own file | It stays where it is. Name the folder under "Folders that keep their own rules" |

- **Do not widen a rule.** A rule that covered two folders does not become a
  rule for every folder unless the plan said so. If a line applies to more than
  one division but not to all, give it to each division it applies to and list
  both homes in the rule map.
- **Dropping a line** is allowed for three reasons only: it duplicates a line
  you can name, it describes the old layout of rules files (such as "read the
  index in the parent folder"), or it was written for an older model.
- **A notes file** is plain reference text with a name no tool loads by itself.
  Create one only where there is detail to hold.
- **A gap** (a folder nobody could place, a kind of work with no folder, a
  missing name) becomes a line marked "to fill" in the root file. Never invent it.

**Write the files** once the routing is decided:

1. **Root `AGENTS.md`.** Fill every token in `templates/root-rules.md`.
   `{{KIT_VERSION}}` is the version in the kit's `.claude-plugin/plugin.json`.
   Build `{{WORKSPACE_NAME}}` and `{{WORKSPACE_PURPOSE}}` from the owner and
   division answers. Dot folders and the backup folder get no map row. A
   nested repository and each kept folder go under "Folders that keep their
   own rules".
   If no division has a skill, write "none" in the Skill column and change the
   sentence above the divisions table to say where the facts are.
   - No root `AGENTS.md`: write the filled section as the file.
   - A root `AGENTS.md` exists: the filled section goes at the top. Below it,
     under a heading "Carried over, not yet placed", keep every old line you
     have not placed. Remove a line from there only when its new home contains
     it. When nothing is left, remove the heading too. The old file is in the
     backup. On Codex the crew's team section also lives in this file: leave it
     in place, as its own headed section.
2. **Root `CLAUDE.md`.**
   - It is a link to `AGENTS.md` (or `AGENTS.md` is a link to it): both names
     already read the same text. Write the root rules into the real file and
     leave the link alone. Never write `@AGENTS.md` through a link: that
     replaces the rules with one line.
   - None: write `templates/CLAUDE.md`.
   - It exists: once its rules are in `AGENTS.md`, leave the one line
     `@AGENTS.md`. Its old text is in the backup. If the user wants to keep it
     as it is, add `@AGENTS.md` as its first line and change nothing else.
3. **Notes files and division skills** named in the routing.
4. **Crew files, if a crew is installed or being installed.** Fill the
   `back-office` skill's `{{FILING_MAP}}` with one line that points at the
   folder map in the root `AGENTS.md`, so the map has one home. Add to the
   workspace block: "Every chat starts in `<root>`. The folder map in its
   `AGENTS.md` decides where work goes."

**Rule map.** Write `rule-map.md` in the backup folder. For each different
text, list the files that shared it, then each rule-carrying line and where it
now lives (file and section) or which of the three reasons applies. Never mark
a line as placed before the destination file contains it.

**Independent check.** Before retiring anything, have a reader that did not do
the routing compare the old texts in `rules-backup.json`, the new files and
`rule-map.md`: the `code-reviewer` helper if it is installed, otherwise a fresh
read-only session. Ask it to find any old rule with no destination, any
destination that does not contain the line, any rule that was widened, and any
two new lines that contradict each other. Fix every confirmed finding. If
neither reader is available, do the comparison yourself and say in the report
that the check was not independent.

## Step 7 — Retire the old files

Only after the rule map is complete and checked:

```bash
python3 <script> retire "<backup>/rules-backup.json" --keep "<folder>" --dry-run
python3 <script> retire "<backup>/rules-backup.json" --keep "<folder>"
```

Give one `--keep` for each folder or file that keeps its own rules. A nested
repository was never backed up, so it needs no `--keep`. Read the dry run's
list against the plan before the real run.

`retire` does its own check. It removes only files that the backup holds an
identical copy of. If any file it would remove has changed since the backup, it
removes nothing: take a new backup and retire from that one. It never removes
the root's own files: those at the root itself and in its dot folders, such as
`.claude/` and `.cursor/`.

## Step 8 — Prove it and report

1. Run `python3 <script> verify "<backup>/rules-backup.json"` and read the
   lines, not the exit code. It exits 1 because the root `AGENTS.md` (and
   `CLAUDE.md`, if you changed it) now differ from the backup. That is
   expected. Any other CHANGED line is a problem: stop and report it. The
   count "not on disk" must equal the number retired.
2. Grep the root file for a leftover `{{`. Check that every folder in the map
   exists and that every notes file and skill named in the map exists. List
   every "to fill" line for the report.
3. **Routing test.** In a fresh session started in the root, ask three filing
   questions with known answers from the map (for example "Where does a new
   invoice for <client> go, and what is it called?"). Each answer must match
   the map. If the crew has golden tasks, add one filing task for each division
   and run `golden.py check`.
4. Mark `PROGRESS.md` "Finished".
5. Report in one message: files before and after, the folders that kept their
   own rules, every "to fill" line, anything under "Carried over, not yet
   placed", the files this skill created, the backup folder and the restore
   command. Tell the user to keep the backup until they are
   sure, and to start a new session so the root file loads.

## Going back

Everything this skill removes or replaces can be put back:

```bash
python3 "<backup>/rules_backup.py" restore "<backup>/rules-backup.json" --dry-run
python3 "<backup>/rules_backup.py" restore "<backup>/rules-backup.json"
python3 "<backup>/rules_backup.py" restore "<backup>/rules-backup.json" --force
```

The plain restore puts back every missing file and leaves changed files alone.
`--force` also puts back the old root files, and saves each file it replaces in
a `replaced-<date>` folder first. `--only "<folder>"` restores one folder.
A restore puts back what the backup holds. It does not remove files this
skill created (notes files, a new root `CLAUDE.md`) or undo skill edits: list
them in the report so the user can delete them by hand if they go back.

## Guardrails

- **The backup comes first.** No root file is written and no file is retired
  before `backup` has succeeded.
- **Never delete a backup**, and never retire with anything but the script.
- **Never invent a location or a fact.** Ask, or leave a clearly marked "to
  fill" line and say so in the report.
- **Leave nested repositories and kept folders alone.**
- **Keep the root file short.** It is read at the start of every chat. It
  points; the skills and notes files explain.
- **No private text in a skill description.** Descriptions are always in
  context; keep client names, paths and credentials out of them.
