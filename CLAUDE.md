# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`zero-to-ai` is the source workspace for Claude Code and Codex skills. Authors run the writing suite in separate projects called Columns.

There is no top-level package manager. The [offline installer](README.md#quick-start) puts all 10 writing skills, `szw_core/` and `.szw-manifest.json` in each selected skills directory. The shared Python package has no `SKILL.md`.

Run writing workflows only in disposable Columns under `/tmp`. Never use this repo or an author's Column as a test project.

## Top-level layout

| Path | Role |
|---|---|
| `skills/basic/` | Meta-skills for authoring skills: `new-skills`, `update-skills`. `update-skills/scripts/` contains the validators used across the repo. |
| `skills/write/` | Ten main skills for setup, help, configuration, progress, article creation, discussion, research, outlining, writing, and review. The shared core sits alongside the skills. |
| `distribution/` | Build the ZIP with `build.py`. Run `install.py` from the unpacked bundle to install, verify or upgrade. See the [R04 and R05 requirements](specs/2026-12-20-install-handoff/requirements.md). |
| `specs/` | [Approved requirements](specs/2026-12-16-writing-core/requirements.md) and [decisions](specs/adr/README.md) define the staged R02 and R03 changes. |
| `study/` | Use the current section of `fan.md` for the command inventory, status model, and directory layout. Older designs are historical. |
| `work/` | Open the current section of `HANDOFF.md` first to resume work. Earlier handoffs, `PLAN-*.md` files and `REVIEW-*.md` reports record past work. |
| `write-progress/` | Historical proposals for editorial decisions, `EDITORIAL_CONTEXT.md`, and article flow. |

For [project discovery tests](tests/writing/README.md#r04), check Claude Code's `/szw-help` under `.claude/skills/` and Codex's `$szw-help` under `.agents/skills/`. Personal installations use `--user` with a temporary HOME for offline tests only. `--host gemini` selects the shared directory. Leave Gemini client use to the author.

Run [handoff tests](tests/writing/README.md#r05) with controlled CLIs only. R05 and M1 use file-based continuity. They require no separate live cross-host trial. Never copy personal instructions, settings or credentials.

## Writing workflow

The [command catalog](skills/write/szw-help/references/commands-catalog.md) distinguishes 10 available skills and 16 planned capabilities. Remove the filename and skill directory from the absolute path of the loaded `SKILL.md` to get `installed`. Use `python3 -B "$installed/szw_core/cli.py"` from the caller's directory for all Column operations. The [CLI](skills/write/szw_core/cli.py) loads modules and templates from the same installation. Retired per-skill scripts, parameters and aliases have no forwarding layer.

- `init "$target"` checks an explicitly chosen existing directory and its ancestors. Never infer permission to initialize from a failed check.
- Run `check` before reading configuration, pause records, indexes, guides or drafts. It requires independent regular files at the nearest `.zero/FORMAT` (exactly `2` and LF) and `.zero/szw-config.json`. On failure stop there, even for queries or refreshes. Leave older projects untouched, without consulting their contents, falling back to an outer Column, adding a marker or migrating them.
- Use only filtered `config` output. Never open local settings. Static `help` and a [standalone interview](skills/write/szw-discuss/references/topic-grill.md) using only the conversation need no Column. For guide updates request `szw-init` separately.
- `new` registers the article, its index row and any requested existing series link before moving an inbox note from `pending` to `done`. Resolve existing drafts by explicit slug, current article directory, unique valid pause record, then sole active draft. Stop at an invalid target or ambiguity. Neither `progress` nor `help --next` grants write permission.

## How szw-* skills are structured

Keep the following conventions when editing the `szw-*` skills.

- **`SKILL.md`** with frontmatter `name` + `description` (must contain a `Use when ...` trigger) and an explicit "When to use / When not to use" section. Validators enforce this.
- **Five stages** use `discuss`, `research`, `outline`, `write` and `review` in that order. Require confirmation of intent and outline. Drafting and polishing need current 01–03. Only confirmed style preferences guide writing.
  - `prepare <stage>` returns read-only JSON context, including a `version`. Keep the target, action and scope such as `--section S2` or `--rerun` consistent through submission.
  - Research, writing and review default to manual. Before [enabling one stage](skills/write/szw-config/SKILL.md), confirm the CLI, model and material with the author. Only Claude Code and Codex support automatic calls. Changing targets disables that stage. Queries, preparation, cancellation and revalidation never send material.
  - Only on an explicit execution request for an authorized stage, call `handoff <stage> --slug <slug>` with the original ordinary preparation version on stdin and the same scope. Let the core select materials. Review the returned `content` locally and retain all author decisions. On failure explain manual steps. On changing hosts, repeat `check`, article selection and preparation.
  - `commit <stage>` receives stdin JSON including that version. For hand edits, show changes and recheck the original via `--action revalidate` on both calls with author confirmation. Preserve stale downstream files and re-review changed drafts.
  - To archive an abandoned draft, use `prepare discuss --action abort` and `abort discuss` with explicit confirmation and a reason. Versions for other actions are invalid.
- **Templates in `templates/`**, references in `references/`, longer flows split out per the progressive-disclosure rule in `skills/basic/new-skills/SKILL.md`.
- **Use `python3` and the standard library only.** Keep shared readers and writers in `szw_core/`.
- **Exit codes are part of the contract.** Check the operation's failure table and the [shared exit codes](specs/adr/ADR-20261216-exit.md) before adding new failure modes. Verify JSON on stdout on success and diagnostics only on stderr on failure. Resolve conflicts (9), prepare again on version mismatch (10), and inspect interrupted writes (11).

Two files track article progress in the target Column.

- `.zero/STATE.md` lists active and recently completed articles.
- `articles/<slug>/ARTICLE.md` records per-article metadata and status. The main path is `created` → `brief_done` → `research_done` → `outline_done` → `draft_done` → `review_failed` or `review_passed`. Discussion can archive an abandoned article. Publishing, normal completion, and pause/resume commands are still planned.

If you change [the index](skills/write/szw-progress/references/state-schema.md) or [article metadata](skills/write/szw-new-article/references/article-md-schema.md), update all core readers and writers, the [Column templates](skills/write/szw-init/templates/README.md), [article template](skills/write/szw-new-article/templates/ARTICLE.md), related `references/*-schema.md`, blueprint and fixtures together.

## Common commands

Run these checks from the repository root, substituting the edited skill and any trigger fixture.

```bash
skill_dir=skills/write/szw-outline
python3 -B skills/basic/update-skills/scripts/quick_validate_skill.py "$skill_dir"
if test -f "$skill_dir/evals/trigger-evals.json"; then
  python3 -B skills/basic/update-skills/scripts/validate_trigger_evals.py "$skill_dir/evals/trigger-evals.json"
fi
python3 -B -m unittest discover -s tests/writing -p 'test_r02*.py' -v
python3 -B -m unittest discover -s tests/writing -v
python3 -B tests/writing/replay_r01.py
```

The two discovery commands run the R02 protections and the full [writing suite](tests/writing/README.md) on the current CLI. Check counts and investigate skips. The last command exports the frozen R01 test inputs from local Git commit `e0de1d1` and replays 32 steps in isolation. Interpret the baseline's instructions and links in that historical checkout.

For a manual check, set `installed` to the absolute path of a complete test installation under `/tmp`. The following runs in a fresh directory and uses the installed templates.

```bash
(
  set -e
  target=$(mktemp -d /tmp/szw-column.XXXXXXXX)
  cd "$target"
  python3 -B "$installed/szw_core/cli.py" init "$target"
  python3 -B "$installed/szw_core/cli.py" check
  python3 -B "$installed/szw_core/cli.py" guides
)
```

`guides` previews changes to the Column's `CLAUDE.md` and `AGENTS.md` without writing. Preserve all text outside managed blocks and require individual consent before replacing edited blocks or removing obsolete ones. Apply only the reviewed selection and version. Follow the [guide refresh instructions](skills/write/szw-init/SKILL.md) for exact inputs.

All writes share the [recovery rules](specs/adr/ADR-20261216-recovery.md). For interrupted writes stop, preserve originals and records, and inspect with `python3 -B "$installed/szw_core/cli.py" recover "$target"`. Use `--apply` only after verifying the operation, checking that conflicts are empty and obtaining author consent. Never use a new version to resubmit an old result.

## Working conventions

- Skill descriptions follow the `[capability]. Use when [contexts]` pattern enforced by `quick_validate_skill.py` — keep the `Use when` trigger phrase or the validator will flag it.
- Skill names are kebab-case; the `szw-` prefix is the namespace for the writing-pipeline ecosystem and should not be reused for unrelated skills.
- Default response language for content in `study/`, `work/`, and `SKILL.md` files is Chinese with English technical terms preserved (paths, command names, frontmatter keys). Match the surrounding file when editing.

<!-- roadmap-dev:start -->
## Writing suite decisions

Follow the [active decisions](specs/adr/README.md). Let authors choose the tool for each command. In a valid column, use the saved article, stage files and status to prepare the next step. A manual choice always takes precedence over optional automatic handoff.

Mark new managed files with format 2. Use older or unmarked inputs as they are. When the meaning is uncertain, present the affected file, choices and consequences for the author to decide. Do not migrate files or reuse a stale preparation version.

On a tool change, check the column, select the article and prepare again. Keep queries read-only. Return the saved artifact, status, open questions and next action. Only an authorized stage may send a limited request. Commit locally with the original preparation version. If an input uses a newer format, ask the author to upgrade the reader.

M1 covers Claude Code and Codex project discovery and offline personal installation. R06 and M4 retain their own scope.
<!-- roadmap-dev:end -->
