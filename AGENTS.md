# Repository Guidelines

## Project Structure & Module Organization

This repository authors reusable Claude Code/Codex skills. Skill packages live under `skills/basic/` (skill-authoring utilities) and `skills/write/` (the `szw-*` writing workflow). Each skill starts with `SKILL.md` and may include `scripts/`, `templates/`, `references/`, or `evals/`.

Read the current section of `work/HANDOFF.md` before continuing in-flight work. Use the current section of `study/fan.md` for command names, article states, and directory layout. Check the [approved requirements](specs/2026-12-16-writing-core/requirements.md) and [decisions](specs/adr/README.md) for the R02 and R03 boundaries. Older study notes, handoff entries, and `write-progress/` provide historical context.

The [10 writing skills](skills/write/szw-help/references/commands-catalog.md) use a single [Python CLI](skills/write/szw_core/cli.py). [Install the complete set](README.md#quick-start) from one checkout. The sibling `szw_core/` has no `SKILL.md`. `szw-init` handles guide updates and `szw-discuss` handles standalone topic interviews. Both can be requested separately. Keep retired script paths, arguments and aliases out of the current workflow.

## Build, Test, and Development Commands

There is no top-level build or package manager. Validate the part you change. Run these checks from the repository root, substituting the skill and fixture paths as needed.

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

After checking skill structure and any trigger fixture, run the R02 protections and the full [writing suite](tests/writing/README.md) against the current CLI. Check discovery counts and investigate skips. Replay the 32 frozen R01 steps separately from local commit `e0de1d1`. Leave the baseline and its instructions unchanged.

Exercise writing commands only in disposable Columns under `/tmp`, never in this repository or a real Column. Keep the caller's working directory and use absolute paths to the installed copy. For new Columns, pass an explicit existing target to `python3 -B "$installed/szw_core/cli.py" init "$target"`.

Before reading Column data, run `python3 -B "$installed/szw_core/cli.py" check`. The nearest `.zero/` must contain two independent regular files, `FORMAT` (exactly `2` and LF) and `szw-config.json`. On failure stop there, including for queries and guide updates. Leave old projects untouched and start elsewhere. Never fall back to an outer Column or add the marker by hand. Static help and standalone interviews need no Column data.

Use the CLI's filtered configuration. Never open local settings or echo retired fields. Preview both Column guides with `guides`. Preserve unselected text and obtain individual approval for replacing edited blocks or removing obsolete ones. Apply only the reviewed selection and version under the [guide rules](skills/write/szw-init/templates/guides.md).

## Writing operations

- Resolve the target by explicit slug, current article directory, unique valid pause record, then sole active article. Stop on an invalid explicit target, ambiguity or index conflict. Progress recommendations do not authorize writes.
- Keep `prepare <stage>` read-only, including `--rerun`. Pass the original `version` in stdin JSON to `commit <stage>` with matching slug and scope. For a confirmed abandonment use `prepare discuss --action abort` and `abort discuss`. Never attach a new version to an old result.
- Respect author confirmation of intent and outline. Drafting needs valid 01–03. For manual edits, show differences, use `--action revalidate` on both calls and confirm the current original. Preserve downstream files and invalidate stale approvals. Re-review changed drafts. Research and review stay in the current host. Only author-confirmed style rules guide writing.
- On interrupted writes, preserve the journal and originals. Inspect with `recover "$target"`. Follow [recovery instructions](skills/write/szw-init/SKILL.md) and use `--apply` only after verifying the operation, resolving conflicts and obtaining approval. Recovery handles interrupted writes. Pause and resume remain planned.

## Coding Style & Naming Conventions

Python targets `python3`, uses four-space indentation, type hints, descriptive docstrings, and standard-library dependencies only. Preserve the prepare and commit phases and [exit-code meanings](specs/adr/ADR-20261216-exit.md). Keep shared checks in `szw_core`. Distinguish target or state conflicts (9), expired, missing or mismatched versions (10) and lock, write or recovery failures (11).

Use kebab-case for skill directories and frontmatter names. Writing-pipeline skills use the `szw-` namespace. Every `SKILL.md` description should follow `[capability]. Use when [context]` and include explicit “When to use” and “When not to use” guidance. Match surrounding language: repository workflow documents are generally Chinese with English paths, commands, and schema keys retained.

## Testing Guidelines

Run `quick_validate_skill.py` for every changed skill. For script changes, test success and documented failure paths in disposable fixtures, verify success JSON on stdout, errors on stderr, generated Markdown, unchanged files on rejection and state transitions. Name trigger fixtures `evals/trigger-evals.json`. Schema changes require updating all consumers, [templates](skills/write/szw-init/templates/README.md), related `references/*-schema.md` files, the blueprint and tests. Review fixture differences before changing expected output.

## Commit & Pull Request Guidelines

Recent history favors concise, imperative Conventional Commit subjects such as `feat: add topic-grill skill` and `docs: add design specs`. Use `feat:`, `docs:`, `fix:`, or `chore:` as appropriate and keep each commit focused.

Pull requests should explain the affected workflow, list validation commands run, and call out schema or exit-code changes. Link relevant plans or issues and include representative before/after output when behavior changes. Never commit `.env` files, keys, generated caches, or target-Column content.
