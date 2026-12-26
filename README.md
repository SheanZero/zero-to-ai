# zero-to-ai

**AI writing skills for independent authors.** Use the `szw-*` skills to choose an angle, check sources, outline an article, and revise it in your own voice. Your brief, evidence, draft, and review live together as Markdown files you can open in any editor.

[Quick start](#quick-start) · [Article workflow](#article-workflow) · [Stage handoffs](#stage-handoffs) · [Upgrades](#verify-and-upgrade) · [Roadmap](specs/roadmap.md)

## What it looks like

Suppose your build took six minutes yesterday and three today. You want to write *How caching cut our build time in half*.

- **Discuss the claim.** Are you reporting one observation or making a recommendation for other teams?
- **Check the evidence.** Compare the build logs, commit, runner, and cache state. If the runner also changed, the timings alone cannot tell you how much the cache helped.
- **Draft and review.** Describe what you observed, explain what remains uncertain, and give readers a way to repeat the comparison. Check that the headline makes the same claim as the article.

Each step leaves a record. If a reviewer questions the headline, you can go back to the evidence, revise one section, and review the new draft.

## Quick start

Use Python 3.9+ and its standard library on a local filesystem with directory locks, hard links and exclusive renames. See the [technical notes](specs/tech-stack.md) for requirements.

### 1. Install and verify the offline bundle

Use a ZIP from a trusted source. If you have one, set `archive` to its absolute path and skip the build. To build a test ZIP from the repository root, run these commands in a shell.

```bash
release=$(mktemp -d /tmp/szw-release.XXXXXXXX)
archive="$release/szw-1.0.1.zip"
python3 -B distribution/build.py --version 1.0.1 --output "$archive"
```

Extract into an empty folder outside the project. Keep the ZIP for future checks. The manifest checks file integrity. Always run the installer from the extracted bundle.

```bash
bundle=$(mktemp -d /tmp/szw-package.XXXXXXXX)
python3 -B -m zipfile -e "$archive" "$bundle"
```

**Project install.** A column is a project folder for articles that share an audience and editorial guidelines. This example creates a disposable folder. For your own project, replace the first line with `target="/absolute/path/to/project"` pointing to an existing directory outside this repository. Keep at least one `--host` option.

```bash
target=$(mktemp -d /tmp/szw-column.XXXXXXXX)
python3 -B "$bundle/install.py" install --project "$target" --host claude --host codex &&
  python3 -B "$bundle/install.py" verify --project "$target" --host claude --host codex
```

Check for `verified` in each result and note the project path printed under `directory`. Claude Code uses `.claude/skills/` and Codex uses `.agents/skills/` under the project root. Each directory gets ten skills, the matching `szw_core/` and `.szw-manifest.json`. Installation leaves drafts and guides alone. For existing columns the installer first checks the format. Leave older projects intact and choose a separate folder if the format is unsupported.

**Personal install (optional).** To use the corresponding directories under `$HOME`, choose `--user` in place of `--project "$target"`. Set `target` to a separate project folder for writing.

```bash
python3 -B "$bundle/install.py" install --user --host claude --host codex &&
  python3 -B "$bundle/install.py" verify --user --host claude --host codex
```

### 2. Open the project and start a column

Start a new session in the project root. Enter these requests in chat. Begin with help and check that the skills come from the intended installation. The [host checks](tests/writing/README.md#r04) cover project discovery and invocation for Claude Code and Codex. Personal installs have offline checks only. `--host gemini` selects the same directory as Codex. The installer processes it once. Gemini use is manual, with no discovery or execution test.

| Task | Claude Code | Codex |
| --- | --- | --- |
| List the ten available skills offline | `/szw-help` | `$szw-help` |
| Set up a **new** column here | `/szw-init` | `$szw-init` |
| Inspect settings | `/szw-config show` | `$szw-config show` |
| Check a registered article | `/szw-progress 2026-12-build-cache` | `$szw-progress 2026-12-build-cache` |

Choose one setup method for a new column. Skip setup for existing columns.

- **Guided setup.** Ask [`szw-init`](skills/write/szw-init/SKILL.md) to initialize the project. It always uses the current directory, and a directory holds one column. It asks about your other columns and reads their settings, or articles you name, only with your permission. Confirm the positioning, audience, article types, platforms, language and editorial rules, and optionally let it learn habits from writing samples you name. Review `COLUMN.md`, `EDITORIAL_CONTEXT.md` and `ROADMAP.md`.
- **Shell trial.** Use the [default templates](skills/write/szw-init/templates/README.md) from the installed copy. In the same shell, set `skill` to the absolute path of the `SKILL.md` the host loaded. The example uses the Codex project copy. For Claude Code substitute `.claude` for `.agents`. For a personal install use `$HOME` in place of `$target` on the first line only. Removing the filename and skill directory gives `installed`. A new column needs at least one article type, passed as JSON on standard input.

```bash
skill="$target/.agents/skills/szw-help/SKILL.md"
installed="${skill%/*/*}"
cd "$target" &&
  python3 -B "$installed/szw_core/cli.py" help &&
  python3 -B "$installed/szw_core/cli.py" init --name "Build notes" --profile <<'JSON'
{"article_types": [{"key": "build-notes", "label": "Build notes", "note": "State the run conditions and compare results."}]}
JSON
```

From the column root or an article subdirectory, keep your working directory. Always use the absolute CLI path from that installation. Run `check` before accessing column material. The following commands are read-only.

```bash
python3 -B "$installed/szw_core/cli.py" check &&
  python3 -B "$installed/szw_core/cli.py" guides
```

Check for `"format": 2` and the expected `root`. The nearest `.zero/` must contain two independent regular files, `FORMAT` (exactly `2` and one LF) and `szw-config.json`. If the check fails, stop there. Never fall back to an outer column.

A column gets two guides. `AGENTS.md` serves Codex and also Antigravity, which you run yourself. Antigravity has not been tested.

To refresh just `CLAUDE.md` and `AGENTS.md`, ask `/szw-init` for a [guide preview](skills/write/szw-init/templates/guides.md). Approve changes to edited blocks and removals of obsolete blocks individually. Text outside the selection stays in place. Preview again if the files, templates or selection change.

### Ask in your own words

[`szw-help`](skills/write/szw-help/SKILL.md) and [`szw-progress`](skills/write/szw-progress/SKILL.md) sort everyday requests into six intents: progress, continue writing, find a topic, polish, illustrate and review. The [intent table](skills/write/szw-help/references/commands-catalog.md#按说法找入口) says which command handles each one. These two entries only suggest. You start the writing command yourself. If you name an article by title or keyword, they ask you to confirm it first.

Inside `articles/<slug>/`, `help --next` recommends that article. Elsewhere it ranks all active articles. `selected_by` in the result says which rule applied. Illustrations and resuming a paused draft are still planned. To find a topic, ask `szw-research` (see below), or let `szw-discuss` interview you from the conversation alone.

### Find a recent topic

In a column, ask [`/szw-research`](skills/write/szw-research/SKILL.md) for recent angles on a subject, for example `/szw-research What could I write about library opening hours this month?` It asks only for the subject if you leave it out, and covers the last 30 days by default. Asking for this lets the host search the web. Say so if you want it to stay offline. The answer keeps events and discussion apart and lists sources, counterexamples and what it could not open.

Nothing is saved until you ask. A saved record goes to `.zero/scouting/`, and you can name it later when you discuss an article. It creates no article.

### 3. Create an article

For a conversation only, ask [`/szw-discuss`](skills/write/szw-discuss/SKILL.md) to interview you about the idea using only what you tell it. This needs no column and saves nothing.

In chat, use `/szw-new-article Did caching cut our build time in half?` in Claude Code or `$szw-new-article Did caching cut our build time in half?` in Codex.

Choose one of the column's article types (a column with a single type can skip this) and confirm the proposed identifier, also called a slug. It names the article folder. For the shell trial, use the equivalent CLI command below instead. The last command prepares a discussion without saving a brief.

```bash
slug=2026-12-build-cache
python3 -B "$installed/szw_core/cli.py" check &&
  python3 -B "$installed/szw_core/cli.py" new --slug "$slug" --type build-notes \
    --title "Did caching cut our build time in half?" &&
  python3 -B "$installed/szw_core/cli.py" prepare discuss --slug "$slug"
```

To check the same article from its directory, keep `installed` from the shell trial and run the following.

```bash
(
  cd "$target/articles/$slug" &&
    python3 -B "$installed/szw_core/cli.py" check &&
    python3 -B "$installed/szw_core/cli.py" progress article --slug "$slug"
)
```

You can also start from an existing note. Add `--from-inbox idea` to `new` for `inbox/pending/idea.md` and optionally `--series engineering` for an existing `series/engineering/INDEX.md`. The note moves intact to `inbox/done/` only after the article, index and requested series link are registered. A name conflict or duplicate source stops the operation.

To bring in a Markdown draft you have already written, ask `szw-new-article` to import it and name the file. The skill suggests how much of it to keep, and you choose.

```bash
python3 -B "$installed/szw_core/cli.py" new --slug 2026-12-river --type build-notes \
  --from-file='/path/to/draft.md' --approach partial_edit --scope='Walking home'
```

`--approach` is required: `from_scratch` treats the draft as raw material, `keep_stance` keeps your argument, and `partial_edit` limits changes to the headings you name with `--scope`. Use `--scope-whole` only when the draft has no headings. Your file stays where it is. An exact copy is saved as `articles/<slug>/00-original.md` with its checksum, and later stages stop if that copy changes. An imported draft still needs a confirmed brief, research and outline before drafting, polishing or review.

## Article workflow

After registering an article, continue with `szw-discuss`. Use one request at a time. With several drafts open, check progress and include the slug, for example `/szw-discuss 2026-12-build-cache` or `$szw-discuss 2026-12-build-cache`. In other examples, replace the leading `/` with `$` for Codex.

| Claude Code | Codex | What to check before continuing | Saved in the article folder |
| --- | --- | --- | --- |
| [`/szw-new-article`](skills/write/szw-new-article/SKILL.md) | `$szw-new-article` | Title, article type, source material, and target platforms | `ARTICLE.md` |
| [`/szw-discuss`](skills/write/szw-discuss/SKILL.md) | `$szw-discuss` | Who the piece is for, what readers gain, what it promises, which claims need evidence, and what falls outside its scope | `01-brief.md` |
| [`/szw-research`](skills/write/szw-research/SKILL.md) | `$szw-research` | Sources for each claim with location, dates and whether the original was read, counterevidence, conflicts for you to decide, and gaps | `02-research.md` |
| [`/szw-outline`](skills/write/szw-outline/SKILL.md) | `$szw-outline` | The reader question, claims, sources, counterexample and payoff of each section, and where a figure would help | `03-outline.md` |
| [`/szw-write`](skills/write/szw-write/SKILL.md) | `$szw-write` | The draft, its wording, and whether it still sounds like you | `04-draft.md` |
| [`/szw-review`](skills/write/szw-review/SKILL.md) | `$szw-review` | Factual errors, weak arguments, and sections to revise | `05-review.md` |

Confirm the brief and outline before saving each one. Drafts and polished text are shown to you first and saved after you agree, unless you ask to save directly. When you update one claim in a saved research report, the evidence for the others stays word for word and the old report is kept as a snapshot. Drafting and polishing require a current brief, research report and outline. By default, the host where you started each stage does the work.

**Writing section by section.** Ask to write one section at a time. An unfinished draft is saved with `partial: true` and the article shows as `drafting`, so a new session can pick up the next section. For a partial edit of an imported draft, everything outside the headings you named stays word for word. The original headings move below the section headings. If a kept sentence no longer fits, you confirm the change and it is recorded as `bridges` in `ARTICLE.md`.

**Polishing and earlier versions.** A polish save returns a `check` that lists removed and added numbers, links, quotes and code. It only informs you and does not compare Chinese numerals. Ask for an earlier version and the skill reads it with `progress history`, shows the difference and saves it again only after you agree. Snapshots are never cleaned up automatically.

To polish an existing second section, ask `/szw-write 2026-12-build-cache S2 --mode polish`, then run `/szw-review 2026-12-build-cache`. A changed draft needs a fresh review. A HIGH issue blocks a passing verdict. The current workflow ends with a reviewed draft.

Ask `/szw-discuss` to archive a draft only if you have decided to abandon it. Confirm the slug and reason. The entire article folder moves to `articles/archived/<slug>/`.

### Stage handoffs

**Choose a tool for each command.** For example, after approving the brief in Claude Code, open the same column in Codex and ask `$szw-research 2026-12-build-cache`. No tool pairing or configuration change is needed. If you choose to handle this step yourself, the skill skips automatic calls even when a standing preference is enabled.

The new session checks the column, selects the article and prepares the stage from the files on disk. The [skill catalog](skills/write/szw-help/references/commands-catalog.md#跨工具接续) lists inputs and outputs. Each saved step identifies the article, its state, the result, open questions and the next action. Read-only requests leave the files alone.

New outputs carry [file format 2](specs/adr/README.md#output-format). In a valid column, older files and files without a version remain usable as they are. Only ambiguity that affects the task calls for a question with options and their consequences. A newer unsupported file needs a newer reader. The suite never runs a migration.

**To request a second opinion from another CLI**, use [`szw-config`](skills/write/szw-config/SKILL.md). Research, writing and review each start with `tool=current`, `model=default` and `auto=false`. Anyone who can edit `.zero/szw-config.json` can change these permissions. For a shared or unfamiliar column, inspect the filtered settings and validate them with the author before sending anything.

For example, in Codex, make these requests separately. In Claude Code use `/` instead of `$` and choose `codex` as the destination.

1. `$szw-config show` displays settings. Ask `$szw-config set stages.research.tool claude` to select Claude Code for research. Check `$szw-config get stages.research`. Selecting a tool alone sends nothing.
2. If you approve sending research material to `claude/default`, ask `$szw-config set stages.research.auto true --expect-tool claude --expect-model default`. This permission persists across articles in the column and can use your account quota. It applies only when you ask to execute research.
3. After confirming the brief, ask `$szw-research 2026-12-build-cache Check only C1 and bring back a suggestion`. The receiving CLI gets the label and note of the article's type, that claim and any matching public source excerpts. A partial check leaves the full research report intact.
4. To stop future calls, use `$szw-config set stages.research.auto false`. Changing the tool or model also switches off that stage. Check the new target before enabling it again.

For writing, `stages.write` covers the label and note of the article's type, the intent, the brief's promise and reader payoff, the drafting mode, relevant outline with its reader questions, sources and figure notes, claims, the full evidence and diagnosis for those claims in `02-research.md`, confirmed style (habits taken from setup samples carry their source name and date) and any needed draft or feedback. A section edit limits the material to that section. For a partial edit of an imported draft, only sections marked entirely for editing are sent, and `local_sections` lists the rest for you to finish locally. For review, `stages.review` covers the label and note of the article's type, the current draft and its supporting material, including the same evidence and diagnosis. These carry source locations, the dates you checked them and your decisions on conflicting sources. If you enabled either stage before this version, the skill tells you about this before the first call. Writing now also sends the promise, reader payoff and mode listed above. Other article types, your positioning and your editorial rules stay local. The original host reviews the candidate, checks your decisions and uses the original preparation version to save. Asking a question, previewing, cancelling or revalidating an edit never triggers a call.

Only automatic calls require [this release's isolation settings](specs/tech-stack.md#handoff) for Claude Code 2.1.332 or Codex CLI 0.162.1. Gemini is manual only. If isolation fails, a source is private or the response is invalid, continue manually. The suite does not retry or switch tools on its own.

### Editing and recovery

- **Edited a stage file (01–05)?** Ask [`/szw-progress`](skills/write/szw-progress/SKILL.md) to show the changed files and stale results. Ask the corresponding skill to revalidate your edits. Confirm the exact text on disk. Revalidation preserves the file exactly as edited. A change to the brief makes downstream work stale, but it stays available for comparison.
- **Working with several drafts?** Specify the slug. Without one, the CLI checks the current article folder, a single valid pause record, then a sole active draft. Resolve ambiguous choices yourself. A recommendation never selects a draft for writing.
- **Interrupted during a save?** Stop other writes. Run `python3 -B "$installed/szw_core/cli.py" recover "$target"` with the actual column root. This only inspects the operation. Keep any conflicting files and recovery records intact. If `pending` is true, the operation matches, and `conflicts` is empty, review the proposed rollback or cleanup before authorizing [recovery with `--apply`](skills/write/szw-init/SKILL.md). A setup interrupted before the format marker requires a matching initialization record.

### Where your work lives

| Path in your column | Contents |
| --- | --- |
| `articles/<slug>/` | The files above, including [stage dependencies and status](skills/write/szw-new-article/references/article-md-schema.md) |
| `.zero/STATE.md` | Active articles, next steps, and recent completions or archives |
| `.zero/writing-history/<slug>/` | Snapshots of full drafts and individual section edits, copies of your hand edits and of drafts before a full replacement, plus earlier research reports (`research-NN-…`) |
| `.zero/evidence/` | Sources saved for reuse across articles |
| `.zero/scouting/` | Topic research you chose to save |
| `.zero/style-profile.md` | Review observations and preferences. Only confirmed preferences guide future drafts |

Use [`/szw-config`](skills/write/szw-config/SKILL.md) to inspect or change settings. [`/szw-help`](skills/write/szw-help/SKILL.md) lists the [10 available skills and 16 planned capabilities](skills/write/szw-help/references/commands-catalog.md) offline. Ask for a next step to consult the column.

## Verify and upgrade

Finish pending work first. Run `verify` with the original bundle. Then extract a trusted higher version to a fresh directory, upgrade and verify with that bundle. Keep the original scope and hosts. For personal installations replace `--project "$target"` with `--user` throughout.

```bash
next_archive="/absolute/path/to/szw-1.0.2.zip"
next_bundle=$(mktemp -d /tmp/szw-package.XXXXXXXX)
python3 -B "$bundle/install.py" verify --project "$target" --host claude --host codex &&
  python3 -B -m zipfile -e "$next_archive" "$next_bundle" &&
  python3 -B "$next_bundle/install.py" upgrade --project "$target" --host claude --host codex &&
  python3 -B "$next_bundle/install.py" verify --project "$target" --host claude --host codex
```

Each directory upgrades independently. Read the per-directory results on stderr after a failure. Keep any manual copies, edits and `.szw-install/` recovery files intact. Follow the [bundle instructions](distribution/README.md) and retry only the affected directory. Repeating a complete, identical installation leaves it unchanged. After upgrading or moving the whole set, reopen the project, confirm the loaded path, run `check` and prepare again before saving.

## Project status

All ten skills share [one CLI](skills/write/szw_core/cli.py). Update existing automation to use the new actions and JSON requests. The old script paths, arguments and aliases are retired.

For example, to polish S2, run `prepare write --slug "$slug" --section S2` with the CLI prefix shown above. Review the result and send the [write request](skills/write/szw-write/references/write-schema.md) as JSON on stdin to `commit write --slug "$slug" --section S2`. Include the original `version` and `"mode": "polish"`. If the version expires, prepare again and review the new text. [Integration details](specs/tech-stack.md) cover preparation versions, hand edits and [exit codes](specs/adr/ADR-20261216-exit.md).

Draft import covers saving the original, recording its source and approach, carrying it into the discussion, and holding back drafting and review until the earlier stages are done. You can change the approach or the headings to edit when you save a discussion, and research, outlining and drafting use the original according to the approach. For a partial edit, the outline maps every original heading to a section and marks it as edited or kept, and drafting keeps the text outside the scope word for word. Later units still own these parts of it:

- using the original according to its approach and scope in review, checking the title against its promise and final approval (R17)
- restoring the original heading levels (R19)
- sending the original in a handoff, which needs a separate decision

Upgrading to this version needs a fresh install because the set of runtime files changed. Codex and Antigravity have not been tried in conversation with these features.

Other future work includes idea capture, series management, pause and resume, illustrations, final approval, local platform editions and completion. Recording a target platform does not produce an edition.

The [roadmap](specs/roadmap.md) lists dependencies, reference skills, and acceptance criteria. The [task tracker](TODO.md) records progress. The [mission](specs/mission.md) and [technical design](specs/tech-stack.md) explain the design decisions. These planning documents are in Chinese.

## Contributing

For project development, ask your agent to follow [`roadmap-dev`](skills/workflow/roadmap-dev/SKILL.md) with one or more roadmap IDs, such as `R13 R14 R15`. Use a host with `grill-me`, structured questions, and subagents. The workflow checks dependencies, prepares one worktree, and interviews you before drafting the requirements, plan, and validation criteria. You review the three documents after independent reviewers check them. Implementation requires your approval. The workflow stops after a verified local commit.

The [adversarial review prompts](skills/workflow/roadmap-dev/prompts/) separate shared evidence rules, project consistency, implementation and testing, and rechecking fixes. Use the [review cases](skills/workflow/roadmap-dev/evals/review-cases.md) to compare revisions on the same inputs.

To prepare the [six pinned research sources](reference/README.md) on a fresh checkout, run these commands from the repository root with Python 3 and Git. The [manifest](reference/sources.json) and fetch script are versioned. Source copies stay in the ignored `reference/skills/` directory and are excluded from the writing suite.

```bash
python3 -B reference/fetch.py
python3 -B reference/fetch.py --check
python3 -B skills/workflow/roadmap-dev/scripts/roadmap.py audit
```

Writing skills live in [`skills/write/`](skills/write/). Each writing skill starts with `SKILL.md` and may include templates or references. The sibling [`szw_core/`](skills/write/szw_core/) is a Python package with no skill manifest. Validate each changed skill from the repository root.

```bash
python3 -B skills/basic/update-skills/scripts/quick_validate_skill.py skills/write/szw-outline
python3 -B -m unittest discover -s tests/writing -p 'test_r02*.py' -v
python3 -B -m unittest discover -s tests/writing -v
```

The [writing regression guide](tests/writing/README.md) covers the R02 checks and the full suite on the current entry points. To reproduce the 32 historical R01 steps, run `python3 -B tests/writing/replay_r01.py` from the repository root with Git commit `e0de1d1` available locally. This runs the frozen scripts, templates, and tests in isolation. The [baseline instructions](tests/baseline/README.md) describe that historical checkout.

Test workflow changes in a disposable column under `/tmp`. Include the input, expected files, status changes, and any failure cases in your pull request. Keep personal drafts, credentials, and generated caches out of the repository.

## License

[MIT](LICENSE) · Shean Zero
