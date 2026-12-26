# CLAUDE.md

Guidance for Claude Code in this repository. Codex reads [AGENTS.md](AGENTS.md). The block between the `roadmap-dev` markers at the end is identical in both files.

## What this repo is

`zero-to-ai` is the source workspace for the `szw-*` writing skills, which run in Claude Code and Codex. Authors use the suite in separate projects called Columns. This repo develops, tests and packages it. There is no package manager. All code is `python3` with the standard library only.

Run writing workflows only in disposable Columns under `/tmp`. This repo and an author's real Column are never test projects.

## Resuming development

Work follows [specs/roadmap.md](specs/roadmap.md): units R01–R27 grouped under milestones M1–M4, with W todos in [TODO.md](TODO.md). The ledgers change with every accepted unit, so read the live status from them.

```bash
python3 -B skills/workflow/roadmap-dev/scripts/roadmap.py audit
python3 -B skills/workflow/roadmap-dev/scripts/roadmap.py inspect R06
git worktree list
```

`audit` lists passed units, counts per milestone and milestones ready for joint acceptance. `inspect` takes the IDs under consideration and reports their order and blockers. The worktree list shows batches still in flight.

Then read what the task needs.

| Read | When |
|---|---|
| Current section of [work/HANDOFF.md](work/HANDOFF.md) | Before continuing any work. It names today's entry points and what earlier validation leaves uncovered. |
| The unit's row, shared samples and edge cases in the roadmap | Before scoping an R or M. |
| [specs/mission.md](specs/mission.md), [specs/tech-stack.md](specs/tech-stack.md) | To settle scope, architecture and the validation rules. |
| [specs/adr/README.md](specs/adr/README.md) | Before touching a shared contract or making a cross-unit choice. |
| Current section of [study/fan.md](study/fan.md) | For the command inventory, status model and Column layout. |
| [tests/writing/README.md](tests/writing/README.md) | Before running or extending the regression suite. |

Earlier handoffs, `work/PLAN-*.md`, `work/REVIEW-*.md`, older study notes and `write-progress/` are history.

## Roadmap work goes through roadmap-dev

To start, resume, review or accept any R or M, invoke `/roadmap-dev` ([SKILL.md](skills/workflow/roadmap-dev/SKILL.md)). One batch uses one worktree: dependency check, interview, three spec documents in a dated folder under `specs/`, one round of two independent reviews, the user's approval, implementation by the current agent or by a few batched subagents as the user chose in the interview, one acceptance by a fresh subagent after all task groups unless more checkpoints were agreed, ledger sync, then one local commit. Push, PR, merge and removal of a worktree or branch each need the user's explicit authorization.

- **Worktree.** Branch `claude/YYYY-MM-DD-<ids>-<feature>` in `.claude/worktrees/<name>`, which is git-ignored. Create it with `git worktree add -b` from the chosen base SHA, then enter it with `EnterWorktree` and `path`. The [host table](skills/workflow/roadmap-dev/references/hosts.md) has the remaining Claude Code and Codex differences.
- **Earlier batches.** R01–R05 were built with Codex on `codex/` branches under `~/.codex/worktrees/` and are part of `main`. Leave those worktrees and branches in place.
- **Installation.** `.claude/skills/roadmap-dev` is an untracked symlink in the main workspace, so start sessions there. Recreate a missing link with `mkdir -p .claude/skills && ln -s ../../skills/workflow/roadmap-dev .claude/skills/roadmap-dev`.

## Layout

| Path | Role |
|---|---|
| `skills/write/` | The ten `szw-*` skills and the shared `szw_core/` package, which has no `SKILL.md`. This is the distributed code. |
| `skills/basic/` | `new-skills` and `update-skills`. `update-skills/scripts/` holds the validators used across the repo. |
| `skills/workflow/roadmap-dev/` | The development workflow with its dependency, spec and review-prompt scripts. Excluded from distribution. |
| `distribution/` | `build.py` makes the offline ZIP. `install.py` from the unpacked bundle installs, verifies or upgrades. See [distribution/README.md](distribution/README.md). |
| `specs/` | Mission, tech stack, roadmap, `adr/`, and one dated folder per batch holding `requirements.md`, `plan.md` and `validation.md`. |
| `tests/writing/` | The current regression suite. |
| `tests/baseline/` | The frozen R01 package. Leave it unchanged and replay it only through `tests/writing/replay_r01.py`. |
| `reference/` | Six pinned upstream skills for study, described in [reference/README.md](reference/README.md). Read only the ones named in the unit's roadmap row. Their code is never executed or shipped. |
| `study/`, `work/`, `write-progress/` | The blueprint, handoff records and historical proposals. |

## Writing suite contracts

Apply these when editing anything under `skills/write/` or testing it. The [command catalog](skills/write/szw-help/references/commands-catalog.md) separates available skills from planned capabilities.

**One CLI.** Remove the filename and skill directory from the absolute path of the loaded `SKILL.md` to get `installed`. Every Column operation is `python3 -B "$installed/szw_core/cli.py" <command>` run from the caller's directory. The [CLI](skills/write/szw_core/cli.py) loads modules and templates from the same installation. Retired per-skill scripts, parameters and aliases have no forwarding layer.

**Column access.**

- `init` always uses the current directory and takes no directory argument. It refuses a directory that is already in a Column, and takes `--profile` JSON that must declare `article_types`. A failed `check` never implies permission to initialize.
- Run `check` before reading configuration, pause records, indexes, guides or drafts. It requires independent regular files at the nearest `.zero/FORMAT` (exactly `2` and LF) and `.zero/szw-config.json`. On failure stop there, even for queries or refreshes. Leave older projects untouched: no reading their contents, no fallback to an outer Column, no added marker, no migration.
- Before the setup interview, ask whether the author has other Columns. `inspect "/other/column"` returns only settings and runs after the author agrees to that directory. Articles are read only when the author names them. Reused settings are confirmed one by one. See the [current directory](specs/adr/ADR-20261226-current-directory.md) and [other columns](specs/adr/ADR-20261226-other-columns.md) decisions.
- Use only filtered `config` output and leave local settings unopened. Static `help` and a [standalone interview](skills/write/szw-discuss/references/topic-grill.md) need no Column. Guide updates are a separate `szw-init` request.
- `new` registers the article, its index row and any requested existing series link before moving an inbox note from `pending` to `done`. Resolve an existing draft by explicit slug, current article directory, unique valid pause record, then sole active draft. Stop at an invalid target or ambiguity. `progress` and `help --next` recommend and grant no write permission. Without `--slug`, `help --next` picks the article whose directory you are in and otherwise ranks all active articles, reporting the basis as `selected_by`. Static `help` lists in `intents` which entry handles each kind of request and which kinds are still planned.
- The `scout` commands serve recent-topic research before an article exists. `scout window` computes an inclusive date window and groups links that differ only in tracking parameters. `scout save` writes `.zero/scouting/<name>.md` after the author confirms and never overwrites. `scout list` and `scout show` read records. None of them creates an article or touches the index. The core never goes online. A request for topic research or a fact check lets the host search, with public facts only in the queries. See the [scouting](specs/adr/ADR-20261223-scouting.md) and [network](specs/adr/ADR-20261223-network.md) decisions.
- `new --from-file` imports one author-named draft and requires the author to choose `--approach`: `from_scratch`, `keep_stance` or `partial_edit`. Only `partial_edit` takes a scope, given as exact headings with `--scope='…'`, or `--scope-whole` when the draft has none. The source file is read once and left alone. Its exact bytes become `articles/<slug>/00-original.md`, and `ARTICLE.md` records the approach, scope, source name and SHA-256. The source name, SHA-256 and original never change. The approach and scope can change only in an ordinary `commit discuss`, which marks 02–05 stale. Every `prepare` returns the original as material only and stops with 9 if it no longer matches. Handoffs never include it. R07 delivers saving the original, recording its source and approach, carrying it into the discussion, and the gate on missing 01–03. Research and outlining use the original by approach and never as evidence for outside facts. For a scope of headings, 03 lists every original heading in order on `Original` lines marked `edit` or `keep`, and a named heading covers its subheadings. Drafting and polishing use the original by approach and keep text outside the scope word for word. Still open: using it by approach and scope in review, checking the title promise and final approval (R17), restoring the original heading levels (R19), and putting the original in handoffs (needs its own decision). See the [original](specs/adr/ADR-20261222-original.md), [approach](specs/adr/ADR-20261222-approach.md), [approach change](specs/adr/ADR-20261223-approach-change.md) and [heading map](specs/adr/ADR-20261223-outline-original.md) decisions.

**Five stages** run in the order `discuss`, `research`, `outline`, `write`, `review`. Intent and outline need the author's confirmation. Drafting and polishing need current 01–03. Only confirmed style preferences guide writing.

- `prepare <stage>` returns read-only JSON context with a `version`. Keep the target, action and scope such as `--section S2` or `--rerun` identical through submission.
- `commit <stage>` takes stdin JSON carrying that version. For hand edits, show the changes and recheck the original with `--action revalidate` on both calls after the author confirms. Preserve stale downstream files and re-review changed drafts.
- A brief needs one nonempty `Reader Payoff`, `Promise`, `Evidence Needed` and `Out of Scope` section besides the thesis and claims. Each diagnosis in a research report needs the claim text from the brief, one or more six-part `Source` lines, `Counter Evidence`, `Confidence`, `Conflict` and `Risk`. Submission, revalidation and handoff candidates share these [checks](specs/adr/ADR-20261223-diagnosis.md). Without a source read in the original, confidence stays below high and risk above L. The author decides conflicts between sources.
- To change an existing `02-research.md`, submit the whole report with `updated_claims`. Passages of undeclared claims must match word for word, and the old report is kept as `research-NN-<time>.md` in the writing history. A follow-up question never commits or uses `--rerun`. See the [update decision](specs/adr/ADR-20261223-report-update.md).
- Each outline section needs one `Reader question`, `Core claim`, `Counterargument` and `Reader payoff`, and at least one `Source` per claim written as `C1 | source | location` copied from that claim's own `Source` in 02. `Visual` is optional and names a structure and its purpose. Sections keep their numbers when reordered. An older outline without these fields must be completed before the first draft, while articles that already have 04 continue. When key evidence is missing, stop and let the author choose. See the [outline](specs/adr/ADR-20261223-outline-fields.md) and [figure](specs/adr/ADR-20261223-outline-visual.md) decisions.
- Article status moves `outline_done` → `drafting` → `draft_done`, with `drafting` only while 04 lacks sections. `commit write` with `partial: true` saves a subset of the outline's sections and `--section S2` can insert a section 04 does not have yet. A partial draft never replaces a complete current one. See the [drafting decision](specs/adr/ADR-20261226-drafting.md).
- For a partial edit scoped by headings, the original headings move below the section headings and text outside the scope must match the original word for word. Only bridging changes the author confirmed are allowed, declared in `bridges` and recorded in `ARTICLE.md`. See the [partial body decision](specs/adr/ADR-20261226-partial-body.md).
- `progress history` lists and returns writing snapshots read-only. Revalidated hand edits and a draft about to be replaced in full are kept. Restoring goes through an ordinary write commit. See the [draft history decision](specs/adr/ADR-20261226-draft-history.md).
- A `polish` commit returns `check`, listing removed and added numbers, links, quotes and code. It is advisory, ignores Chinese numerals and never blocks a save. Show drafted or polished text first and save after the author agrees, unless they asked to save directly.
- A drafting handoff also sends the brief's promise and reader payoff and the drafting mode (`draft`, `polish` or `both`), never the original or `bridges`. Tell authors who enabled drafting earlier before the first call after an upgrade. See the [handoff intent decision](specs/adr/ADR-20261226-handoff-intent.md).
- Research, writing and review default to manual. Before [enabling one stage](skills/write/szw-config/SKILL.md), confirm the CLI, model and material with the author. Only Claude Code and Codex support automatic calls, and changing the target disables that stage. Queries, preparation, cancellation and revalidation send no material.
- On an explicit execution request for an authorized stage, call `handoff <stage> --slug <slug>` with the original ordinary preparation version on stdin and the same scope. The core selects the materials. Review the returned `content` locally and keep every decision with the author. On failure explain the manual steps. After a host change, repeat `check`, article selection and preparation.
- To archive an abandoned draft, use `prepare discuss --action abort` and `abort discuss` with explicit confirmation and a reason. Versions from other actions are invalid.

**Article types and rules.** Each Column declares its own types in the `article_types` setting. The core has no built-in types, `new --type` accepts only declared keys, and `config set article_types` replaces the whole list. Rules in `EDITORIAL_CONTEXT.md` are numbered and cited as `§N.M`. All five `prepare` stages return the current type and the rule index. Setup writes `CLAUDE.md` and `AGENTS.md`. `AGENTS.md` serves Codex and Antigravity, which the author runs manually. Handoff material adds the current type's `label` and `note`, and confirmed style may carry sample source names and dates. Drafting and review handoffs send the whole evidence and diagnosis passages of the selected claims, including source locations, check dates and the author's decisions on conflicts, plus the reader questions, sources and figure notes of the selected sections. For a partial edit only sections marked entirely `edit` are sent, without their `Original` lines, and `local_sections` lists the rest to finish locally. Tell authors who enabled either stage earlier before the first call after an upgrade.

**Article state** lives in two files of the Column. `.zero/STATE.md` lists active and recently completed articles. `articles/<slug>/ARTICLE.md` holds per-article metadata and status, moving `created` → `brief_done` → `research_done` → `outline_done` → `drafting` (only while 04 lacks sections) → `draft_done` → `review_failed` or `review_passed`. Discussion can archive an abandoned article. Publishing, normal completion and pause or resume are still planned.

**Schema changes travel together.** A change to [the index](skills/write/szw-progress/references/state-schema.md) or [article metadata](skills/write/szw-new-article/references/article-md-schema.md) updates every core reader and writer, the [Column templates](skills/write/szw-init/templates/README.md), the [article template](skills/write/szw-new-article/templates/ARTICLE.md), the related `references/*-schema.md`, the blueprint and the fixtures in one change.

**Exit codes are contract.** Success prints JSON on stdout. Failure prints diagnostics on stderr only. Check the operation's failure table and the [shared exit codes](specs/adr/ADR-20261216-exit.md) before adding a failure mode. Resolve conflicts (9), prepare again on a version mismatch (10), and inspect interrupted writes (11).

**Recovery.** All writes share the [recovery rules](specs/adr/ADR-20261216-recovery.md). After an interrupted write, stop, preserve originals and records, and inspect with `recover "$target"`. Use `--apply` only after verifying the operation, confirming that conflicts are empty and getting the author's consent. A new version never resubmits an old result.

**Guides.** `guides` previews changes to the Column's `CLAUDE.md` and `AGENTS.md` without writing. Preserve all text outside managed blocks, get individual consent before replacing an edited block or removing an obsolete one, and apply only the reviewed selection and version. The [refresh instructions](skills/write/szw-init/SKILL.md) give the exact inputs.

## Skill conventions

- Each skill has a `SKILL.md` with frontmatter `name` and `description`, plus explicit "when to use" and "when not to use" sections. The description follows `[capability]. Use when [contexts]`, and `quick_validate_skill.py` flags a missing `Use when`.
- Names are kebab-case. The `szw-` prefix belongs to the writing suite alone.
- `SKILL.md` carries the flow, `templates/` the templates and `references/` the field definitions. Longer flows split out under the progressive-disclosure rule in [new-skills](skills/basic/new-skills/SKILL.md). Deterministic operations and shared readers and writers live in `szw_core/`.
- Content in `study/`, `work/`, `specs/` and `SKILL.md` files is Chinese with English paths, commands and keys. Match the surrounding file.

## Commands

Run from the repository or worktree root, substituting the edited skill.

```bash
skill_dir=skills/write/szw-outline
python3 -B skills/basic/update-skills/scripts/quick_validate_skill.py "$skill_dir"
if test -f "$skill_dir/evals/trigger-evals.json"; then
  python3 -B skills/basic/update-skills/scripts/validate_trigger_evals.py "$skill_dir/evals/trigger-evals.json"
fi
python3 -B -m unittest discover -s tests/writing -p 'test_r02*.py' -v
python3 -B -m unittest discover -s tests/writing -v
python3 -B tests/writing/replay_r01.py
python3 -B -m unittest discover -s skills/workflow/roadmap-dev/tests -v
```

The two `tests/writing` discoveries run the R02 protections and the full suite on the current CLI. The full suite takes about sixteen minutes in one process, so run it in the background. Compare the executed count with [tests/writing/README.md](tests/writing/README.md) and investigate every skip. Discover `tests/writing` only, never all of `tests/`. `replay_r01.py` exports the frozen R01 inputs from local commit `e0de1d1` and replays 32 steps in isolation. The last command covers `roadmap-dev` itself.

Test [installation and discovery](tests/writing/README.md#r04) in isolated projects under `/tmp`: Claude Code finds `/szw-help` under `.claude/skills/`, Codex finds `$szw-help` under `.agents/skills/`. `--user` runs offline with a temporary HOME. `--host gemini` only selects the shared directory, and Gemini client use stays with the author. Run [handoff tests](tests/writing/README.md#r05) with controlled CLIs only. Keep personal instructions, settings and credentials out of tests and evidence.

For a manual check, set `installed` to the absolute path of a complete test installation under `/tmp`.

```bash
(
  set -e
  target=$(mktemp -d /tmp/szw-column.XXXXXXXX)
  cd "$target"
  python3 -B "$installed/szw_core/cli.py" init --profile <<'JSON'
{"article_types": [{"key": "build-notes", "label": "构建记录", "note": "写明运行条件和对照结果。"}]}
JSON
  python3 -B "$installed/szw_core/cli.py" check
  python3 -B "$installed/szw_core/cli.py" guides
)
```

<!-- roadmap-dev:start -->
## Writing suite decisions

Follow the [active decisions](specs/adr/README.md). Let authors choose the tool for each command. In a valid column, use the saved article, stage files and status to prepare the next step. A manual choice always takes precedence over optional automatic handoff.

Mark new managed files with format 2. Use older or unmarked inputs as they are. When the meaning is uncertain, present the affected file, choices and consequences for the author to decide. Do not migrate files or reuse a stale preparation version.

On a tool change, check the column, select the article and prepare again. Keep queries read-only. Return the saved artifact, status, open questions and next action. Only an authorized stage may send a limited request. Commit locally with the original preparation version. If an input uses a newer format, ask the author to upgrade the reader.

M1 covers Claude Code and Codex project discovery and offline personal installation. R06 and M4 retain their own scope.
<!-- roadmap-dev:end -->
