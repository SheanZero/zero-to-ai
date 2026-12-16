# zero-to-ai

**AI writing skills for independent authors.** Use the `szw-*` skills to choose an angle, check sources, outline an article, and revise it in your own voice. Your brief, evidence, draft, and review live together as Markdown files you can open in any editor.

[Quick start](#quick-start) · [Article workflow](#article-workflow) · [Writing skills](skills/write/) · [Roadmap](specs/roadmap.md)

## What it looks like

Suppose your build took six minutes yesterday and three today. You want to write *How caching cut our build time in half*.

- **Discuss the claim.** Are you reporting one observation or making a recommendation for other teams?
- **Check the evidence.** Compare the build logs, commit, runner, and cache state. If the runner also changed, the timings alone cannot tell you how much the cache helped.
- **Draft and review.** Describe what you observed, explain what remains uncertain, and give readers a way to repeat the comparison. Check that the headline makes the same claim as the article.

Each step leaves a record. If a reviewer questions the headline, you can go back to the evidence, revise one section, and review the new draft.

## Quick start

The example below uses Claude Code and Python 3.9 or later on macOS. The Python CLI uses only the standard library. Keep a column on one local filesystem that supports file locks, hard links and exclusive renames. The [technical notes](specs/tech-stack.md) describe the filesystem requirements and planned host tests.

### 1. Install the writing skills

Run this once at the root of a clean checkout. It copies the **10 writing skills and the matching `szw_core/`** into your [personal Claude Code skills directory](https://code.claude.com/docs/en/skills). Keep the folders together when moving the installation. The core loads its modules and the adjacent templates from that location.

If a writing package already exists, the example stops before copying anything. Keep the original installation and try a separate clean profile. This is a manual installation. Automated upgrades and verification across all three hosts are [planned](specs/roadmap.md#r04).

```bash
python3 -B - <<'PY'
from pathlib import Path
from shutil import copytree, ignore_patterns

source = Path("skills/write")
names = "init config new-article progress help discuss research outline write review"
skills = [source / f"szw-{name}" for name in names.split()]
core = source / "szw_core"
if not all((p / "SKILL.md").is_file() for p in skills):
    raise SystemExit("Start in the root of a complete checkout.")
if not (core / "cli.py").is_file():
    raise SystemExit("Missing the matching szw_core.")

dest = Path.home() / ".claude/skills"
if dest.is_symlink() or dest.parent.is_symlink():
    raise SystemExit("Choose a profile with a regular skills directory.")
dest.mkdir(parents=True, exist_ok=True)
for path in dest.iterdir():
    if path.name.lower().startswith("szw-") or path.name.lower() == "szw_core":
        raise SystemExit(f"Existing installation at {path}. No packages copied.")
skip = ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".env*", ".szw-*")
for package in [*skills, core]:
    copytree(package, dest / package.name, ignore=skip)
PY
```

### 2. Start a column

A **column** is a folder for articles that share an audience and editorial guidelines. Use a new directory outside this repository and any existing column. Leave older projects intact. The tools stop at an unsupported format before reading private material or writing anything, even for progress checks and guide updates. Never add a marker by hand, scan for old drafts or initialize inside an older column.

Choose one setup method.

- **Guided setup.** Open Claude Code in a new folder and run [`/szw-init`](skills/write/szw-init/SKILL.md). Confirm the directory, audience, topics, language and editorial rules. Review `COLUMN.md`, `EDITORIAL_CONTEXT.md` and `ROADMAP.md`. Any personal notes in the folder stay in place.
- **Shell trial.** Run the following from a shell to use the [default templates](skills/write/szw-init/templates/README.md). This creates the directory and leaves you there.

```bash
installed="$HOME/.claude/skills"
target="$HOME/trial-column"
mkdir "$target" && cd "$target" &&
  python3 -B "$installed/szw_core/cli.py" init "$target" --name "Build notes"
```

From the column or an article subdirectory, keep your working directory and use the absolute path to the installed CLI. Run `check` before accessing any column material. The following commands are read-only.

```bash
installed="$HOME/.claude/skills"
python3 -B "$installed/szw_core/cli.py" check &&
  python3 -B "$installed/szw_core/cli.py" guides
```

Check for `"format": 2` and the expected `root`. The nearest `.zero/` must contain two independent regular files, `FORMAT` (exactly `2` and one LF) and `szw-config.json`. If the check fails, stop there. Never fall back to an outer column.

To refresh just `CLAUDE.md` and `AGENTS.md`, ask `/szw-init` for a [guide preview](skills/write/szw-init/templates/guides.md). Approve changes to edited blocks and removals of obsolete blocks individually. Text outside the selection stays in place. Preview again if the files, templates or selection change.

### 3. Create an article

For a conversation only, ask [`/szw-discuss`](skills/write/szw-discuss/SKILL.md) to interview you about the idea using only what you tell it. This needs no column and saves nothing.

To register the example, open Claude Code in your column and run the following.

```text
/szw-new-article Did caching cut our build time in half?
```

Choose `tech-blog` and confirm the proposed identifier, also called a slug. It names the article folder. For the shell trial, use the equivalent CLI command below instead. The last command prepares a discussion without saving a brief.

```bash
slug=2026-12-build-cache
python3 -B "$installed/szw_core/cli.py" check &&
  python3 -B "$installed/szw_core/cli.py" new --slug "$slug" --type tech-blog \
    --title "Did caching cut our build time in half?" &&
  python3 -B "$installed/szw_core/cli.py" prepare discuss --slug "$slug"
```

You can also start from an existing note. Add `--from-inbox idea` to `new` for `inbox/pending/idea.md` and optionally `--series engineering` for an existing `series/engineering/INDEX.md`. The note moves intact to `inbox/done/` only after the article, index and requested series link are registered. A name conflict or duplicate source stops the operation.

## Article workflow

If you just created the example article, continue with `/szw-discuss`. Run one command at a time in your column. With several articles in progress, run `/szw-progress` first and specify the slug, for example `/szw-discuss 2026-12-build-cache`.

| Command | What to check before continuing | Saved in the article folder |
| --- | --- | --- |
| [`/szw-new-article`](skills/write/szw-new-article/SKILL.md) | Title, article type, source material, and target platforms | `ARTICLE.md` |
| [`/szw-discuss`](skills/write/szw-discuss/SKILL.md) | Who the piece is for, what it argues, and what falls outside its scope | `01-brief.md` |
| [`/szw-research`](skills/write/szw-research/SKILL.md) | Sources for each claim, counterevidence, and gaps that need more work | `02-research.md` |
| [`/szw-outline`](skills/write/szw-outline/SKILL.md) | What each section contributes and which evidence supports it | `03-outline.md` |
| [`/szw-write`](skills/write/szw-write/SKILL.md) | The draft, its wording, and whether it still sounds like you | `04-draft.md` |
| [`/szw-review`](skills/write/szw-review/SKILL.md) | Factual errors, weak arguments, and sections to revise | `05-review.md` |

Confirm the brief and outline before saving each one. Drafting and polishing require a current brief, research report and outline. Research and review stay in the current host. Tool preferences alone never authorize sending your work elsewhere.

To polish an existing second section, ask `/szw-write 2026-12-build-cache S2 --mode polish`, then run `/szw-review 2026-12-build-cache`. A changed draft needs a fresh review. A HIGH issue blocks a passing verdict. The current workflow ends with a reviewed draft.

Ask `/szw-discuss` to archive a draft only if you have decided to abandon it. Confirm the slug and reason. The entire article folder moves to `articles/archived/<slug>/`.

### Editing and recovery

- **Edited a stage file (01–05)?** Ask [`/szw-progress`](skills/write/szw-progress/SKILL.md) to show the changed files and stale results. Ask the corresponding skill to revalidate your edits. Confirm the exact text on disk. Revalidation preserves the file exactly as edited. A change to the brief makes downstream work stale, but it stays available for comparison.
- **Working with several drafts?** Specify the slug. Without one, the CLI checks the current article folder, a single valid pause record, then a sole active draft. Resolve ambiguous choices yourself. A recommendation never selects a draft for writing.
- **Interrupted during a save?** Stop other writes. Run `python3 -B "$installed/szw_core/cli.py" recover "$target"` with the actual column root. This only inspects the operation. Keep any conflicting files and recovery records intact. If `pending` is true, the operation matches, and `conflicts` is empty, review the proposed rollback or cleanup before authorizing [recovery with `--apply`](skills/write/szw-init/SKILL.md). A setup interrupted before the format marker requires a matching initialization record.

### Where your work lives

| Path in your column | Contents |
| --- | --- |
| `articles/<slug>/` | The files above, including [stage dependencies and status](skills/write/szw-new-article/references/article-md-schema.md) |
| `.zero/STATE.md` | Active articles, next steps, and recent completions or archives |
| `.zero/writing-history/<slug>/` | Snapshots of full drafts and individual section edits |
| `.zero/evidence/` | Sources saved for reuse across articles |
| `.zero/style-profile.md` | Review observations and preferences. Only confirmed preferences guide future drafts |

Use [`/szw-config`](skills/write/szw-config/SKILL.md) to inspect or change settings. [`/szw-help`](skills/write/szw-help/SKILL.md) lists the [10 available skills and 16 planned capabilities](skills/write/szw-help/references/commands-catalog.md) offline. Ask for a next step to consult the column.

## Project status

All ten skills share [one CLI](skills/write/szw_core/cli.py). Update existing automation to use the new actions and JSON requests. The old script paths, arguments and aliases are retired.

For example, to polish S2, run `prepare write --slug "$slug" --section S2` with the CLI prefix shown above. Review the result and send the [write request](skills/write/szw-write/references/write-schema.md) as JSON on stdin to `commit write --slug "$slug" --section S2`. Include the original `version` and `"mode": "polish"`. If the version expires, prepare again and review the new text. [Integration details](specs/tech-stack.md) cover preparation versions, hand edits and [exit codes](specs/adr/ADR-20261216-exit.md).

Future work includes multi-host installation and handoffs, broader article types, draft import, idea capture, series management, pause and resume, illustrations, final approval, local platform editions and completion. Recording a target platform does not produce an edition.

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
