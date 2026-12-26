# Repository Guidelines

## Project Structure & Module Organization

This repository authors reusable Claude Code/Codex skills. Skill packages live under `skills/basic/` (skill-authoring utilities) and `skills/write/` (the `szw-*` writing workflow). Each skill starts with `SKILL.md` and may include `scripts/`, `templates/`, `references/`, or `evals/`.

Read the current section of `work/HANDOFF.md` before continuing in-flight work. Use the current section of `study/fan.md` for command names, article states, and directory layout. Check the [writing core](specs/2026-12-16-writing-core/requirements.md), [installation and handoff](specs/2026-12-20-install-handoff/requirements.md) and [decisions](specs/adr/README.md) for R02–R05 boundaries, [column setup](specs/2026-12-22-column-init/requirements.md) for R06, [draft import](specs/2026-12-22-article-import/requirements.md) for R07 and [topic research, discussion and fact checks](specs/2026-12-23-topic-research/requirements.md) for R09–R11. See [drafting and polish](specs/2026-12-26-drafting-polish/requirements.md) for R13 and R14. Older study notes, handoff entries, and `write-progress/` provide historical context.

The [10 writing skills](skills/write/szw-help/references/commands-catalog.md) use a single [Python CLI](skills/write/szw_core/cli.py). Build the [offline ZIP](README.md#quick-start) with `distribution/build.py`. Use the extracted `install.py` for `install`, `verify` and `upgrade`. The sibling `szw_core/` has no `SKILL.md`. `szw-init` handles guide updates and `szw-discuss` handles standalone topic interviews. Both can be requested separately. Keep retired script paths, arguments and aliases out of the current workflow.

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

Test [installation and discovery](tests/writing/README.md#r04) only in isolated projects under `/tmp`. Claude Code uses `.claude/skills/` and `/szw-help`. Codex uses `.agents/skills/` and `$szw-help`. For `--user` tests use a temporary HOME offline. `--host gemini` only selects the shared directory. Leave Gemini client use to the author.

Use [controlled CLIs](tests/writing/README.md#r05) for handoff tests. R05 and M1 use file-based continuity. They require no separate live cross-host trial. Keep personal files, credentials and settings out of tests and evidence.

Exercise writing commands only in disposable Columns under `/tmp`, never in this repository or a real Column. Derive `installed` from the absolute path of the loaded `SKILL.md` by removing the filename and skill directory. Keep the caller's working directory. For new Columns, run `python3 -B "$installed/szw_core/cli.py" init --profile` from the directory that becomes the Column. It takes no directory argument and refuses a directory that is already in a Column. The JSON on stdin must declare `article_types` (1–12 entries with `key`, `label` and `note`). There are no built-in types. With the author's permission for that directory, `inspect "/other/column"` returns another Column's settings read-only. Read only the articles the author names.

Before reading Column data, run `python3 -B "$installed/szw_core/cli.py" check`. The nearest `.zero/` must contain two independent regular files, `FORMAT` (exactly `2` and LF) and `szw-config.json`. On failure stop there, including for queries and guide updates. Leave old projects untouched and start elsewhere. Never fall back to an outer Column or add the marker by hand. Static help and standalone interviews need no Column data.

Use the CLI's filtered configuration. Never open local settings or echo retired fields. Preview both Column guides with `guides`. Preserve unselected text and obtain individual approval for replacing edited blocks or removing obsolete ones. Apply only the reviewed selection and version under the [guide rules](skills/write/szw-init/templates/guides.md).

## Writing operations

- Resolve the target by explicit slug, current article directory, unique valid pause record, then sole active article. Stop on an invalid explicit target, ambiguity or index conflict. Progress recommendations do not authorize writes. Without `--slug`, `help --next` picks the article whose directory you are in and otherwise ranks all active articles, reporting the basis as `selected_by`. Static `help` lists in `intents` which entry handles each kind of request and which kinds are still planned.
- The `scout` commands serve recent-topic research before an article exists. `scout window` computes an inclusive date window and groups links that differ only in tracking parameters. `scout save` writes `.zero/scouting/<name>.md` after the author confirms and never overwrites. `scout list` and `scout show` read records. None of them creates an article or touches the index. The core never goes online. A request for topic research or a fact check lets the host search, with public facts only in the queries. See the [scouting](specs/adr/ADR-20261223-scouting.md) and [network](specs/adr/ADR-20261223-network.md) decisions.
- `new --from-file` imports one author-named draft and requires the author to choose `--approach`: `from_scratch`, `keep_stance` or `partial_edit`. Only `partial_edit` takes a scope, given as exact headings with `--scope='…'`, or `--scope-whole` when the draft has none. The source file is read once and left alone. Its exact bytes become `articles/<slug>/00-original.md`, and `ARTICLE.md` records the approach, scope, source name and SHA-256. The source name, SHA-256 and original never change. The approach and scope can change only in an ordinary `commit discuss`, which marks 02–05 stale. Every `prepare` returns the original as material only and stops with 9 if it no longer matches. Handoffs never include it. R07 delivers saving the original, recording its source and approach, carrying it into the discussion, and the gate on missing 01–03. Research and outlining use the original by approach and never as evidence for outside facts. For a scope of headings, 03 lists every original heading in order on `Original` lines marked `edit` or `keep`, and a named heading covers its subheadings. Drafting and polishing use the original by approach and keep text outside the scope word for word. Still open: using it by approach and scope in review, checking the title promise and final approval (R17), restoring the original heading levels (R19), and putting the original in handoffs (needs its own decision). See the [original](specs/adr/ADR-20261222-original.md), [approach](specs/adr/ADR-20261222-approach.md), [approach change](specs/adr/ADR-20261223-approach-change.md) and [heading map](specs/adr/ADR-20261223-outline-original.md) decisions.
- Keep `prepare <stage>` read-only, including `--rerun`. Pass the original `version` in stdin JSON to `commit <stage>` with matching slug and scope. For a confirmed abandonment use `prepare discuss --action abort` and `abort discuss`. Never attach a new version to an old result.
- A brief needs one nonempty `Reader Payoff`, `Promise`, `Evidence Needed` and `Out of Scope` section besides the thesis and claims. Each diagnosis in a research report needs the claim text from the brief, one or more six-part `Source` lines, `Counter Evidence`, `Confidence`, `Conflict` and `Risk`. Submission, revalidation and handoff candidates share these [checks](specs/adr/ADR-20261223-diagnosis.md). Without a source read in the original, confidence stays below high and risk above L. The author decides conflicts between sources.
- To change an existing `02-research.md`, submit the whole report with `updated_claims`. Passages of undeclared claims must match word for word, and the old report is kept as `research-NN-<time>.md` in the writing history. A follow-up question never commits or uses `--rerun`. See the [update decision](specs/adr/ADR-20261223-report-update.md).
- Each outline section needs one `Reader question`, `Core claim`, `Counterargument` and `Reader payoff`, and at least one `Source` per claim written as `C1 | source | location` copied from that claim's own `Source` in 02. `Visual` is optional and names a structure and its purpose. Sections keep their numbers when reordered. An older outline without these fields must be completed before the first draft, while articles that already have 04 continue. When key evidence is missing, stop and let the author choose. See the [outline](specs/adr/ADR-20261223-outline-fields.md) and [figure](specs/adr/ADR-20261223-outline-visual.md) decisions.
- Article status moves `outline_done` → `drafting` → `draft_done`, with `drafting` only while 04 lacks sections. `commit write` with `partial: true` saves a subset of the outline's sections and `--section S2` can insert a section 04 does not have yet. A partial draft never replaces a complete current one. See the [drafting decision](specs/adr/ADR-20261226-drafting.md).
- For a partial edit scoped by headings, the original headings move below the section headings and text outside the scope must match the original word for word. Only bridging changes the author confirmed are allowed, declared in `bridges` and recorded in `ARTICLE.md`. See the [partial body decision](specs/adr/ADR-20261226-partial-body.md).
- `progress history` lists and returns writing snapshots read-only. Revalidated hand edits and a draft about to be replaced in full are kept. Restoring goes through an ordinary write commit. See the [draft history decision](specs/adr/ADR-20261226-draft-history.md).
- A `polish` commit returns `check`, listing removed and added numbers, links, quotes and code. It is advisory, ignores Chinese numerals and never blocks a save. Show drafted or polished text first and save after the author agrees, unless they asked to save directly.
- A drafting handoff also sends the brief's promise and reader payoff and the drafting mode (`draft`, `polish` or `both`), never the original or `bridges`. Tell authors who enabled drafting earlier before the first call after an upgrade. See the [handoff intent decision](specs/adr/ADR-20261226-handoff-intent.md).
- Respect author confirmation of intent and outline. Drafting needs valid 01–03. For manual edits, show differences, use `--action revalidate` on both calls and confirm the current original. Preserve downstream files and invalidate stale approvals. Re-review changed drafts. Only author-confirmed style rules guide writing.
- Article types belong to each Column (`article_types` in the configuration) and `new --type` accepts only those keys. All five `prepare` stages return the current type and the numbered rule index (`§N.M`). Setup writes `CLAUDE.md` and `AGENTS.md` only. `AGENTS.md` serves Codex and Antigravity, which the author runs manually.
- Automatic handoff material includes the current type's `label` and `note`, and confirmed style may carry sample source names and dates. Other types, positioning and editorial rules stay local. Drafting and review handoffs send the whole evidence and diagnosis passages of the selected claims, including source locations, check dates and the author's decisions on conflicts, plus the reader questions, sources and figure notes of the selected sections. For a partial edit only sections marked entirely `edit` are sent, without their `Original` lines, and `local_sections` lists the rest to finish locally. Tell authors who enabled either stage earlier before the first call after an upgrade.
- Research, writing and review default to manual. Verify [stage settings](skills/write/szw-config/SKILL.md) with the author before enabling one stage for a specific CLI and model. Only Claude Code and Codex support automatic handoff. Changing the target disables that stage. Queries, preparation, cancellation and revalidation never trigger a handoff.
- Only on an explicit execution request for an authorized stage may the original host call `handoff <stage> --slug <slug>`. Use the ordinary prepare version on stdin and match the scope through commit. Never forward the full context. Review the returned `content` locally, reserve decisions for the author and commit only with that original version. On failure offer manual steps. On switching hosts run `check`, select the article and prepare again.
- On interrupted writes, preserve the journal and originals. Inspect with `recover "$target"`. Follow [recovery instructions](skills/write/szw-init/SKILL.md) and use `--apply` only after verifying the operation, resolving conflicts and obtaining approval. Recovery handles interrupted writes. Pause and resume remain planned.

## Coding Style & Naming Conventions

Python targets `python3`, uses four-space indentation, type hints, descriptive docstrings, and standard-library dependencies only. Preserve the prepare and commit phases and [exit-code meanings](specs/adr/ADR-20261216-exit.md). Keep shared checks in `szw_core`. Distinguish target or state conflicts (9), expired, missing or mismatched versions (10) and lock, write or recovery failures (11).

Use kebab-case for skill directories and frontmatter names. Writing-pipeline skills use the `szw-` namespace. Every `SKILL.md` description should follow `[capability]. Use when [context]` and include explicit “When to use” and “When not to use” guidance. Match surrounding language: repository workflow documents are generally Chinese with English paths, commands, and schema keys retained.

## Testing Guidelines

Run `quick_validate_skill.py` for every changed skill. For script changes, test success and documented failure paths in disposable fixtures, verify success JSON on stdout, errors on stderr, generated Markdown, unchanged files on rejection and state transitions. Name trigger fixtures `evals/trigger-evals.json`. Schema changes require updating all consumers, [templates](skills/write/szw-init/templates/README.md), related `references/*-schema.md` files, the blueprint and tests. Review fixture differences before changing expected output.

## Commit & Pull Request Guidelines

Recent history favors concise, imperative Conventional Commit subjects such as `feat: add topic-grill skill` and `docs: add design specs`. Use `feat:`, `docs:`, `fix:`, or `chore:` as appropriate and keep each commit focused.

Pull requests should explain the affected workflow, list validation commands run, and call out schema or exit-code changes. Link relevant plans or issues and include representative before/after output when behavior changes. Never commit `.env` files, keys, generated caches, or target-Column content.

<!-- roadmap-dev:start -->
## Writing suite decisions

Follow the [active decisions](specs/adr/README.md). Let authors choose the tool for each command. In a valid column, use the saved article, stage files and status to prepare the next step. A manual choice always takes precedence over optional automatic handoff.

Mark new managed files with format 2. Use older or unmarked inputs as they are. When the meaning is uncertain, present the affected file, choices and consequences for the author to decide. Do not migrate files or reuse a stale preparation version.

On a tool change, check the column, select the article and prepare again. Keep queries read-only. Return the saved artifact, status, open questions and next action. Only an authorized stage may send a limited request. Commit locally with the original preparation version. If an input uses a newer format, ask the author to upgrade the reader.

M1 covers Claude Code and Codex project discovery and offline personal installation. R06 and M4 retain their own scope.
<!-- roadmap-dev:end -->
