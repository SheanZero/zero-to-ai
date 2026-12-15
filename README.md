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

The current workflow is best suited to technical blogs, product reviews, industry analysis, and advice for developers. This walkthrough uses Claude Code on macOS or Linux with Git, Bash, and Python 3.

### 1. Install the writing skills

The commands below copy the writing skills and their helpers into your [personal Claude Code skills directory](https://code.claude.com/docs/en/skills). They skip the legacy Wiki packages and leave existing installations untouched. If you already have a checkout, skip the first two lines and run the remaining commands from the repository root.

```bash
git clone https://github.com/SheanZero/zero-to-ai.git
cd zero-to-ai

mkdir -p "$HOME/.claude/skills"
for src in skills/write/szw-*; do
  case "$src" in
    */szw-wiki-*) continue ;;
  esac
  dest="$HOME/.claude/skills/${src##*/}"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    printf 'Already installed, skipping %s\n' "$dest"
    continue
  fi
  cp -R "$src" "$dest"
done
```

### 2. Start a column

A **column** is a folder for articles that share an audience and editorial guidelines. Keep it separate from this source repository. Start a fresh Claude Code session in a new, empty directory.

```bash
mkdir "$HOME/my-column" && cd "$HOME/my-column" && claude
```

Run `/szw-init` in Claude Code. Describe your audience, topics, and preferred language. Choose **No** if asked to enable the optional Wiki layer. Review the generated `COLUMN.md` and `EDITORIAL_CONTEXT.md` before starting your first article.

### 3. Create an article

```text
/szw-new-article Did caching cut our build time in half?
```

Choose `tech-blog` for this example. Confirm the proposed article identifier, also called a slug. Claude Code uses it to name the article folder. Add your build logs or links to the source material section of `ARTICLE.md`.

## Article workflow

If you just created the example article, continue with `/szw-discuss`. Run one command at a time in your column. With several articles in progress, run `/szw-progress` first and confirm which one you want to work on.

| Command | What to check before continuing | Saved in the article folder |
| --- | --- | --- |
| [`/szw-new-article`](skills/write/szw-new-article/SKILL.md) | Title, article type, source material, and target platforms | `ARTICLE.md` |
| [`/szw-discuss`](skills/write/szw-discuss/SKILL.md) | Who the piece is for, what it argues, and what falls outside its scope | `01-brief.md` |
| [`/szw-research`](skills/write/szw-research/SKILL.md) | Sources for each claim, counterevidence, and gaps that need more work | `02-research.md` |
| [`/szw-outline`](skills/write/szw-outline/SKILL.md) | What each section contributes and which evidence supports it | `03-outline.md` |
| [`/szw-write`](skills/write/szw-write/SKILL.md) | The draft, its wording, and whether it still sounds like you | `04-draft.md` |
| [`/szw-review`](skills/write/szw-review/SKILL.md) | Factual errors, weak arguments, and sections to revise | `05-review.md` |

To revise just the second section, run `/szw-write S2 --mode polish`, then `/szw-review` again. Check the original sources yourself before publishing. The current workflow ends with a reviewed draft.

### Where your work lives

| Path in your column | Contents |
| --- | --- |
| `articles/<slug>/` | The article files listed above |
| `.zero/STATE.md` | Active articles, their status, and suggested next steps |
| `.zero/writing-history/<slug>/` | Snapshots of full drafts and individual section edits |
| `.zero/evidence/` | Sources saved for reuse across articles |
| `.zero/style-profile.md` | Writing preferences collected during review when style capture is enabled |

Use [`/szw-progress`](skills/write/szw-progress/SKILL.md) to check your place, [`/szw-config`](skills/write/szw-config/SKILL.md) to inspect settings, and [`/szw-help`](skills/write/szw-help/SKILL.md) for the command catalog. Some catalog entries are planned. Check [the source directory](skills/write/) for available packages.

## Project status

The writing suite is under active development. The current release plan covers a shared Python core, installation across Claude Code, Codex, and Gemini CLI, broader support for nontechnical writing, article illustrations, and local editions for blogs, WeChat, X, and Xiaohongshu. The legacy Wiki packages are scheduled for removal.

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

Writing skills live in [`skills/write/`](skills/write/). Each package starts with `SKILL.md` and may include scripts, templates, or reference material. Validate each changed package from the repository root.

```bash
python3 skills/basic/update-skills/scripts/quick_validate_skill.py skills/write/szw-outline
```

Test workflow changes in a disposable column under `/tmp`. Include the input, expected files, status changes, and any failure cases in your pull request. Keep personal drafts, credentials, and generated caches out of the repository.

## License

[MIT](LICENSE) · Shean Zero
