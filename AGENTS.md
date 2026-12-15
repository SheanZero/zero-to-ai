# Repository Guidelines

## Project Structure & Module Organization

This repository authors reusable Claude Code/Codex skills; it is not a runtime application. Skill packages live under `skills/basic/` (skill-authoring utilities) and `skills/write/` (the `szw-*` writing workflow). Each package starts with `SKILL.md` and may include `scripts/`, `templates/`, `references/`, or `evals/`.

Use `study/fan.md` as the canonical specification for command names, article states, and directory layout. `study/` contains broader design notes, `work/HANDOFF.md` records current implementation status, and `write-progress/` is historical context. Read `work/HANDOFF.md` before continuing in-flight work.

## Build, Test, and Development Commands

There is no top-level build, package manager, or project-wide test suite. Validate the part you change:

```bash
python3 skills/basic/update-skills/scripts/quick_validate_skill.py skills/write/szw-outline
python3 skills/basic/update-skills/scripts/validate_trigger_evals.py path/to/evals/trigger-evals.json
```

The first checks skill frontmatter, naming, length, and local links; the second validates trigger-evaluation fixtures. Exercise behavior by running the relevant script directly against a synthetic Column under `/tmp`. Do not run `szw-*` workflows against this repository itself.

## Coding Style & Naming Conventions

Python targets `python3`, uses four-space indentation, type hints, descriptive docstrings, and standard-library dependencies only. Preserve existing exit-code contracts and the common `prepare-<verb>.py` / `finalize-<verb>.py` phase pattern.

Use kebab-case for skill directories and frontmatter names. Writing-pipeline skills use the `szw-` namespace. Every `SKILL.md` description should follow `[capability]. Use when [context]` and include explicit “When to use” and “When not to use” guidance. Match surrounding language: repository workflow documents are generally Chinese with English paths, commands, and schema keys retained.

## Testing Guidelines

Run `quick_validate_skill.py` for every changed skill. For script changes, test success and documented failure paths in disposable fixtures, verify stdout JSON or generated Markdown, and confirm state transitions. Name trigger fixtures `evals/trigger-evals.json`. Schema changes require updating all consumers and the related `references/*-schema.md` files.

## Commit & Pull Request Guidelines

Recent history favors concise, imperative Conventional Commit subjects such as `feat: add topic-grill skill` and `docs: add design specs`. Use `feat:`, `docs:`, `fix:`, or `chore:` as appropriate and keep each commit focused.

Pull requests should explain the affected workflow, list validation commands run, and call out schema or exit-code changes. Link relevant plans or issues and include representative before/after output when behavior changes. Never commit `.env` files, keys, generated caches, or target-Column content.
