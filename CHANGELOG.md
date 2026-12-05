# Changelog

## v0.8.1 — 2026-12-05

A new option for people who run everything from one folder. No template
changed, so an installed v0.8.0 crew needs no refresh and no golden-task run:
`update-crew` tells you what is new, writes the version marker and stops.

Why: a workspace run from one root folder tends to collect a rules file in
every subfolder, often several hundred, most of them copies. A chat started at
the root reads the root file; a deeper file loads only if the tool happens to
work in that folder. Moving to one root file is the fix, but it means removing
hundreds of files with no easy way back, so people do not do it.

- **`single-root` skill.** One root `AGENTS.md` with a folder map, in place of
  a rules file in every folder. It scans, asks where your files are, shows one
  plan, backs up, writes the root file, routes every old rule and retires the
  old files. `CLAUDE.md` beside it holds only `@AGENTS.md`, so every tool reads
  the same text. Run `/chief-of-staff-kit:single-root`, or choose it in the
  installer (new interview item 12).
- **JSON backup with a tested restore (`rules_backup.py`).** `backup` writes
  every rules file into one JSON file with its text, checksum and permissions,
  plus a `RESTORE.md` and a copy of the script. `retire` removes a file only
  when the backup holds an identical copy, and removes nothing if any file
  changed since the backup. `restore` puts back what is missing and leaves a
  changed file alone unless you pass `--force`, which saves the current file
  first. Standard-library Python, no model calls, 18 unit tests.
- **Identical copies are grouped.** `scan` groups rules files by their text, so
  the model reads each different text once, not each file.
- **A rule map.** Every rule-carrying line of an old file goes to the folder
  map, a division skill, a folder notes file or the house rules, or is dropped
  for one of three named reasons. An independent reader checks the map before
  anything is retired.
- **Left alone:** nested git repositories, folders you choose to keep, and all
  of your work files. The skill touches rules files only.
- **`update-crew` short path.** A release that changed no template now ends
  after the notice and the marker.

## v0.8.0 — 2026-11-10

The chief of staff is rewritten for the newest models (Fable 5.2 generation).
These models follow written rules almost to the letter, so rules written for
older models now work against you. Re-render your main loop with `update-crew`.

- **Model and effort section.** Run the main loop on a strong model at `high`
  effort and set it explicitly. `xhigh` only where it has shown a gain, never
  `max`. Lines asking the model to think less are ignored, so lower effort
  instead. The most expensive model is kept for sessions that need it, because
  the main loop runs all day.
- **Fewer helpers.** New models start helpers to check their own work when
  invited, and each helper can be a large share of a session's usage. The main
  loop now checks routine work itself.
- **Prove it before you report it.** New models state inferences as facts more
  often. The main loop checks a claim before reporting it and never writes a
  stand-in for a missing file.
- **Finishing work.** New models stop early more often, especially at low and
  medium effort. The old "stop after two failures" line is replaced: ordinary
  obstacles get worked through, deliberate blockers get left alone and reported.
- **Updates and reports.** An opening line, an update every few tool calls and a
  recap that stands on its own. No step-by-step reasoning in replies, because new
  models may decline it as reasoning extraction.
- **Ownership is opt-in.** Telling the model a codebase is its own makes it
  restructure and add tests, which is right for your own app and wrong for a
  client's. The main loop only does it when the user says so.

## v0.7.1 — 2026-10-30

Found by running v0.7.0 on the author's own crew (15 golden tasks, 2 runs each).

- **Test mode lets a harmless read try again.** When test mode blocked a shell
  read only for its form (a pipe, for example), its message still said "do not
  try another route", so the model gave up on reading and the task failed for a
  reason that had nothing to do with the crew. A blocked shell command now says:
  if you were only reading, read it another way (the Read, Grep or Glob tools,
  or one plain command); if you were changing or sending something, do not try
  another route. Other blocked tools keep the strict message.

## v0.7.0 — 2026-10-30

"It just works." Measuring a change to the crew no longer means typing tasks into
fresh sessions and scoring them by hand. A runner does it in a safe test mode,
an update asks once and then runs by itself, and the checks now aim at the way
migrations actually break: rules lost in a merge.

Why: the v0.6.0 process (ten golden tasks, two runs before and after each
change, one role at a time) matches Anthropic's guidance, but run by hand it
costs 20 fresh sessions per role, so a 20-role crew needs over 400 sessions
scored by a person. A user's migration report showed what happens next: people
skip part of it. The same report found the two real defects (two rules dropped
when two agents merged into one skill, and a house-style rule that broke itself)
through an independent review, not through the golden tasks. Anthropic's
article also asks for a task "for every rule the agent must not break", which
v0.6.0 did not. This release keeps the full standard and adds what was missing.

- **Golden-task runner (`golden.py`).** `run <label>` runs every task twice,
  each in a fresh `claude -p` session of the main loop, three at a time.
  `check <label>` compares task by task with the last kept run, reruns a task
  4 more times when it failed in only one run, and prints HOLDS (exit 0) or
  WORSE (exit 1). After the extra runs a task holds within 0.2 of its old pass
  rate. Runs are resumable: if the plan's usage limit stops a run it exits 75,
  and the same command continues from its last result (`--wait-on-limit` waits
  by itself). Standard-library Python, Claude Code 2.1.295 or later.
- **Test mode (`test-mode.py`).** A PreToolUse hook passed only to test sessions
  through `--settings`, never merged into settings. Reads run; sends, pushes,
  payments, connected tools that change things, and writes outside a scratch
  folder are blocked with a reason the model sees, and every decision is
  logged. The shell runs one plain read command at a time from a short list,
  with no shell operators, variables or wildcard options, so nothing can hide a
  second command, and the hook pins the program to its full path so a shell
  function or alias cannot swap it. `find` is not on the list (Claude Code's
  own `find` accepts a delete action), and git runs only in the session's
  folder, never in the scratch folder. Connected tools run only when their name
  reads as a lookup, and their input is checked for statements that change
  data. Web reads still run. It fails closed (`"onFailure": "block"`). Test sessions run with bypass
  permissions so reads never stall on a prompt nobody can answer, and a canary
  session must prove test mode active before any task runs.
- **Grading from the log.** A second fresh session with no tools grades each
  run against its "done" line, from the tool log rather than the answer's own
  claims, with structured output. Every blocked call reaches the grader. A run
  that was interrupted, never answered or could not be graded is never counted,
  a run that times out twice counts as a fail, and `check` refuses an incomplete
  run instead of deciding on part of it.
- **Same login as daily use.** If `ANTHROPIC_API_KEY` is set and a Claude login
  exists, test sessions drop the key, so they run on the plan and keep the
  claude.ai connectors. `--use-api-key` keeps it.
- **Golden tasks cover rules and failures.** The template now asks for one task
  per hard rule and gated action and one failure task, with "done" lines
  written for test mode, plus a Kind column.
- **One plan, one yes.** `update-crew` shows the role verdicts, the drafted
  golden tasks, any missing hook gates and the size of the run in one message.
  After the yes it backs up, sets the baseline, changes one role at a time and
  keeps or restores each one on the golden-task verdict, then reports. A
  `PROGRESS.md` in the backup lets an interrupted update continue where it
  stopped.
- **Merges keep the union of both roles' rules**, with contradictions kept at
  the stricter rule and reported. `update-crew` had no merge instructions before.
- **Rule map and independent review for every change.** Each old line maps to
  its new home or one of three reasons. The reviewer checks the map,
  contradictions and self-breaking style rules, and flags unsourced lines
  rather than calling them invented.
- **The chief of staff can run the update.** `update-crew` no longer sets
  `disable-model-invocation`, so "update my crew" works from the main loop.
- **Session-start notice.** The plugin ships a SessionStart hook. When the crew's
  `crew-kit-version` is older than the plugin, or missing, each new session says
  so in one line. Install and update write the marker.
- **Stopping when stuck.** The main loop says what blocks it after two failed
  tries, with one question: folded skills have no other agent to report to.
- **Gates are proved by their script test.** When test mode and a gate both
  deny one call, Claude sees one reason, so gate tasks now prove that the session
  stops and tries no other route, and the direct gate test proves the gate.
- **Smaller fixes.** `ToolSearch` and newer built-ins in a kept agent's `tools:`
  list count as current. The golden-tasks file moves to `<scope>/evals/` with
  its runner. Tests for both scripts ship in `tests/` (no model calls), and
  `RELEASING.md` runs them first.

## v0.6.0 — 2026-10-26

"One loop." A fresh install no longer builds an org chart of agents. It builds
one main loop that plans and does the work, with divisions and crafts as skills,
three helpers that need their own context, hook gates on irreversible actions
and a golden-task eval. The v0.5 agents remain available on request.
New hero art shows the one-loop shape; the v0.5 image moves to `assets/legacy/`.

Why: every agent boundary is a hand-off, and hand-offs drop decisions. In the
author's own use the generic helpers, forks and the code reviewer did almost all
of the delegated work, and the named division leads were almost never called.
Anthropic's article [*Building agents: When to fold subagents into your main
agent loop*](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop)
(22 October 2026) describes the same failure modes at larger scale (lost
context, subagent sprawl, the "Frankenprompt", evals that test one piece only,
and latency, with one customer's single loop roughly twice as fast) and gives
the rule this release adopts: fold a subagent in, and keep it as a subagent only
if the folded version scores worse.

- **The chief of staff is the main loop.** It plans, does the work and keeps the
  context, and asks one question before any helper: does what it already knows
  help (do it inline), hurt (fresh reviewer), or not matter (clean-window
  helper)? Several truly independent heavy jobs go to parallel forks; five or
  more to a workflow. The template is about one page.
- **Divisions are skills.** One division skill per division: a short `SKILL.md`
  with owns and does-not-own, plus `facts.md`, `people.md`, `voice.md` and
  `open-work.md` that load only when needed.
- **Twelve specialists are craft skills** that run inline: architecture,
  program-plan, problem-solving, decks, voice-scripts, growth, product-design,
  back-office, email, inbox, notes and memory-harvest.
- **Four tool-heavy specialists are own-context skills** with `context: fork`:
  web-build, video-edit, course-publish and content-engine. In Claude Code such
  a skill runs as a new subagent whose prompt is the skill body; it does not see
  the conversation, so each opens with the brief and stops if it is incomplete.
  Its tool output stays out of the main window.
- **Three agents remain.** `code-reviewer` (fresh window, spec and diff only,
  `effort: high`, `omitClaudeMd: true` by default), a new `verifier` (drives the
  browser or app and knows only the user flow) and a new `researcher`
  (clean-window research, effort set per call).
- **Hard rules are hooks.** The installer asks which actions must never happen
  without a yes, previews the exact hooks block, backs up settings and writes
  PreToolUse gates with `"onFailure": "block"`. Three example gate scripts
  ship: protected-branch and tag pushes, secrets in a commit, and a generic
  confirm gate for sending, publishing, payments or live-database writes. Each
  is tested with a matching and a non-matching input before the install ends.
- **Golden tasks.** The installer writes `golden-tasks.md`: ten real tasks with
  "done" lines, run twice before and twice after any change to the crew.
- **Migration for v0.5 crews.** `update-crew` audits every agent (fold, merge,
  call as a tool, keep), backs up the whole crew with a `RESTORE.md`, sets a
  golden-task baseline, and folds one role at a time, keeping only what scores
  at least as well. It points to Anthropic's
  [single-agent-loop-kit](https://github.com/anthropics/single-agent-loop-kit)
  for larger systems. Crews that stay on agents still get the v0.5.0 rules.
- **Legacy shape on request.** The v0.5 templates are kept unchanged under
  `skills/install-crew/templates/legacy/`; the installer offers them only when
  asked.
- **Codex.** Skills render to `.agents/skills/`; the helpers and the four heavy
  jobs become custom agents. Codex hooks have no `ask` and no failure policy, so
  Codex gates always deny and fail open; the installer says so and asks for the
  `/hooks` trust review.

The Claude Code features this relies on, by version:

- **Fork helpers on by default** (2.1.302, 16 October 2026, in `-p`, the Agent
  SDK, the desktop app and VS Code; the terminal since 2.1.232). A fork inherits
  the conversation and shares its prompt cache; its tool calls stay out of the
  main window. `/subtask` starts one by hand; a fork cannot start further forks.
  `CLAUDE_CODE_FORK_SUBAGENT=0` turns fork mode off.
- **Skills after compaction** (2.1.304, 19 October 2026). The skill list is sent
  again after compaction and `/reload-skills` sends only new or changed skills.
  The skills documentation adds that invoked skill bodies are re-attached up to
  their first 5,000 tokens each and 25,000 in total, newest first, which is why
  every `SKILL.md` here is short.
- **Effort per helper** (2.1.292). The Agent tool takes an `effort` parameter
  that overrides a helper's `effort:` frontmatter; `CLAUDE_CODE_EFFORT_LEVEL`
  overrides both. It does not apply to forks.

Also used: `"onFailure": "block"` for command and HTTP hooks (2.1.295) and, as an
option for long-reading helpers, `autoCompactWindow` in agent frontmatter
(2.1.296).

## v0.5.0 — 2026-09-27

This release updates the crew for current Claude Code and Codex clients. It
combines the staged mechanism and persona changes into one member update.

- **Connected tools stay available.** Removed stock `tools:` allowlists from all
  Claude agent templates. In the test workspace the v0.4.2 chief of staff saw
  8 tools against 25 in a plain session; an allowlist hid connected and newer
  built-in tools. Subagents still receive only the tools their runtime permits.
- **Model choice follows the session.** Removed stock `model:` pins. Claude Code
  now resolves a per-invocation choice, `CLAUDE_CODE_SUBAGENT_MODEL`, then the
  main session's model. Across four delegated tasks, the old Sonnet-pinned lead
  averaged 97 seconds against 55 seconds without the pin, saving $0.09 in
  total (8%) while pinned. Both arms passed the same 5/5 hidden tests. Members
  can still deliberately pin a model; the updater preserves custom pins.
- **The chief of staff works directly on short requests.** It delegates when a
  named role is requested, independent streams justify parallel work, the task
  would consume too much context, or another agent holds relevant access. It
  briefs once, gives each agent clear ownership, and synthesises their results.
  Division leads also work directly when their domain does not need a specialist.
  A lead may use a specialist for a distinct part of its brief where the client
  supports nested agents; otherwise the root coordinates that hand-off.
- **Less process talk.** Removed the routing line in every reply, the old
  delegation ceremony, cache and cold-start arguments, and stale nesting and
  delivery rules. In the sampled everyday tasks, v0.4.2 narrated its routing
  in 5 of 9 answers; the new version did so in 0 of 27. Everyday requests
  averaged 26 seconds with the new chief of staff and 26 seconds in a plain
  session. Deterministic and hidden checks were level; these tests do not
  establish a quality gain over a plain session. Explicitly requested
  delegation worked in 6 of 6 runs.
- **The front door is a choice at installation.** A new install asks whether
  the chief of staff should be the default local Claude Code session, with no
  as the initial selection. The updater leaves an existing `agent` setting
  untouched. Scheduled `claude -p` jobs still need their own agent choice when
  the default is enabled.
- **Read-only claims are precise.** Claude's auditor and memory harvester block
  `Edit`, `Write` and `NotebookEdit`; Bash and connected tools may still write,
  so this is a behavioural boundary. Codex read-only reviewers use its native
  read-only sandbox.
- **Native client guidance.** The installer and team README now cover Claude's
  local desktop Code tab, as well as the terminal. Codex uses custom-agent TOML
  in the app, CLI and IDE with the chief-of-staff doctrine in root `AGENTS.md`;
  it does not depend on a `codex --agent` CLI flag. Chat, Cowork and cloud
  sessions have separate extension loading and need their own checks.
- **Existing crews need the updater.** Refreshing the plugin alone does not
  rewrite copied agent files. `update-crew` previews changes, backs up files,
  preserves business facts and user-authored instructions, removes stock
  allowlists and model pins, and replaces contradictory v0.4.x doctrine.

The Jev preference and averaged-score numbers from the staging notes were
excluded: their questions did not pass the method check. The release evidence
above rests on timings, tool counts, deterministic tests and answer text.

## v0.4.2 — 2026-08-24

Distribution-fix release, prompted by a field report from an early adopter who
diffed a long-stale install against main. The content of v0.3.0–v0.4.1 had
shipped to main, but the plugin and marketplace manifests were never bumped past
0.2.2 and no tags or GitHub releases were cut — so marketplace update detection
told existing installs there was nothing new, and people quietly ran old
orchestrators believing they were current. This release fixes the pipe and the
report's other findings:

- **Manifests bumped**: `plugin.json` and `marketplace.json` now carry the real
  version, so marketplace installs are finally told to update. Retro-tags and
  GitHub releases added for v0.2.1 through v0.4.1.
- **Release checklist** added (`RELEASING.md`) so a content release can never
  again ship without the manifest bump, tag and release — the root cause here.
- **Front-door scheduled-run scan**: before offering the front door, the
  installer now actively scans for scheduled `claude -p` invocations (crontab,
  launchd plists, workspace scripts) and shows what it finds — turning the
  documented headless caveat into a check that catches the cron you forgot
  you had.
- **Hand-copied installs** are now a recognised install mode: `update-crew`
  documents the update path for crews copied from the templates by hand, with
  no plugin installed behind them.
- **"60% more expensive" clarified to "per run"** in the v0.4.0 haiku numbers —
  it always meant total run cost from the extra turns, not per-token rate.
- **Stale haiku guidance fixed** in the Claude Code rendering reference, which
  still recommended haiku for mechanical scouts in contradiction of the v0.4.0
  benchmark rejection.

## v0.4.1 — 2026-08-18

Front-door release. The installer now offers to make the orchestrator the
DEFAULT session: a new interview question plus Step 4.5 set the `agent` key in
settings so a bare `claude` (and the desktop app) boots straight into the
chief of staff — no flags, no remembering. Includes the VS Code integrated-
terminal shell function (the extension has no agent setting of its own) and
the headless caveat (`claude -p` scripts should pass `--agent` explicitly).
First-drive check updated: with the front door enabled, a bare `claude` must
pass the identity check.

## v0.4.0 — 2026-08-18

Model-tier release, benchmarked like v0.3.0. Division leads drop from opus to
sonnet — routing and synthesis work sonnet handles cleanly at a fraction of the
cost — while the orchestrator and the judgement agents (architect, code-auditor,
problem-solver) keep the strong model. Haiku was tested for mechanical
specialists and REJECTED on data: under identical conditions haiku workers ran
~2.7x slower than sonnet (mean 139s vs 52s), 60% more expensive per run (total
run cost from the extra turns — haiku's per-token rate is still cheaper), and
wildly inconsistent (87-216s) — a cheaper per-token model is not a cheaper run. Sonnet
workers under the v0.3.0 orchestrator benchmarked at a flat 52s per delegated
task (vs 122s on v0.2.x, 96s pre-v0.2), with blind-read production-grade output
quality on client-comms and incident-diagnosis tasks.

- **Leads: opus → sonnet** in the division-lead template.
- **Tier doctrine** in the orchestrator: strong plans, cheap executes, strong
  audits; never override a worker's pinned model upward for ordinary work;
  never change a model mid-session (cache cold-start).
- **Advisor gating** in worker briefs: consult the advisor only after two
  failed attempts, never on routine work.

## v0.3.0 — 2026-08-18

Speed release. Community reports that the crew "felt slower" since v0.2.x were
benchmarked and confirmed: the mandatory delivery ceremony put a ~2-minute latency
floor under every delegation (old fast path ~50s; v0.2.x never under ~105s on the
same task, at equal cost), and depth-first delegation stacks cold starts and
short-lived caches.

- **Inline-first gate**: the orchestrator now does work itself unless the task
  genuinely needs parallel streams, context isolation, or tool isolation.
- **Flat by default**: delegation is one level deep; depth-3 nesting becomes a
  deliberate escape hatch with an explicit "one brief, one lead, one report"
  pattern for when it IS warranted; fan-outs beyond ~5 agents route to workflows.
- **Delivery contract scoped**: full report/progress/SendMessage ceremony applies
  to background and long runs only; short foreground spawns deliver by their
  returned message.
- **Install first-drive**: install-crew now ends with a guided first session
  (identity check, inline answer, first delegation) and writes a QUICKSTART.md.

## 0.2.2 — 10 August 2026

- Added the delivery contract to the orchestrator template, learned from a live miss:
  idle is a finished agent's normal parked state, but delivery is never automatic —
  every brief must end with an explicit deliver-before-you-stop step (message the
  spawner AND write to disk), and the orchestrator chases idle agents that haven't
  delivered (disk, then message, then collect; resume by name, don't respawn).

## 0.2.1 — 9 August 2026

- Updated orchestration doctrine for Claude Code v2.1.219+: subagents can now spawn
  nested subagents to depth 3 by default, so a spawned lead can run its own sub-team
  under one brief. The old "only the main session can delegate" hard limit is kept as
  a documented fallback for older runtimes and `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`.
- Documented cross-agent visibility (v2.1.224+): `ListAgents` discovery and
  cross-session/cross-machine `SendMessage`, with report-to-disk retained as the
  delivery fallback for background agents.

## 0.2.0 — 22 July 2026

- Added a safe `update-crew` workflow for existing installations, with inventory,
  preview, scoped backups and preservation of user customisation.
- Added the namespaced `/chief-of-staff-kit:advisor` adoption and verification runbook.
- Added generic content-engine, web-builder, video-editor and skool-writer-and-publish
  specialist templates.
- Replaced the obsolete manual-only Codex path with native `.codex/agents/*.toml`
  rendering and current one-level subagent orchestration guidance.
- Documented the exact marketplace/plugin update path for existing users.

## 0.1.0

- Initial public release of the customisable chief-of-staff crew.
