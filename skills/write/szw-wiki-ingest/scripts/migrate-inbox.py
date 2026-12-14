#!/usr/bin/env python3
"""migrate-inbox.py — 将 inbox/*.md（kind: source, read=true）迁移到 resources/。

子命令:
  plan   [--target DIR]                  扫 inbox/，输出 to_migrate JSON
  commit [--target DIR]   < <plan.json>  事务性执行：写 resources + 删 inbox

迁移行为（每个 kind=source + read=true 项）：
  1. 校验 frontmatter 必备字段（type/title/captured/lang）
  2. 规范化文件名：YYYY-MM-DD-<slug>.md
     - 若 inbox 文件名已是该格式则保留
     - 否则用 captured 日期 + title 推导 slug
  3. 不需要 rewrite 附件路径：v2 平铺 inbox/ 与 resources/ 同深度
     （历史 v1 的 inbox/sources/ 位于深 2 层，需要 ../../assets → ../assets；
      v2 起统一为 ![[../assets/...]]）
  4. 写 resources/<new>.md
  5. 删 inbox/<old>.md
  6. 失败回滚：删 resources/<new>.md（inbox 原文件未删）

跳过项：
  - kind != "source"（如 kind: idea 由 /szw-new-article --from-inbox 处理）
  - read != true（用户尚未 review）

退出码：
  0  成功（含 dry-run）
  1  非 szw column / 参数错
  2  inbox/ 不存在
  3  存在 frontmatter 严重错误（plan 时输出 warnings；commit 时拒绝）
  4  commit 阶段部分失败（已尽量回滚；详情看 errors）
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'lib'))
from frontmatter import parse_frontmatter, render_frontmatter  # noqa: E402


REQUIRED_FIELDS = ['type', 'title', 'captured', 'lang']

# Inbox-only fields stripped during migration to resources/.
INBOX_ONLY_FIELDS = {'read', 'read_notes'}

# Resource-specific fields filled with defaults when migrating from inbox.
RESOURCE_DEFAULT_FIELDS = {
    'processed': False,
    'wiki_pages': [],
    'summary': '',
}

CANONICAL_RES_FIELDS_HEAD = ['type', 'title', 'source', 'author', 'captured',
                             'lang', 'tags', 'processed', 'wiki_pages',
                             'summary']

# Filename like: 2026-05-07-foo-bar.md
FILENAME_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})-([a-z0-9][a-z0-9-]*)\.md$')

# v2: inbox/ 与 resources/ 同深度（depth-1），无需 rewrite 附件路径。
# 保留正则用于检测 v1 历史文件（如有）：触发时给出 warning 不自动改写。
LEGACY_ASSETS_REWRITE_RE = re.compile(r'!\[\[\.\./\.\./assets/')


def reorder_dict(d: dict, head_order: list) -> dict:
    out = {}
    for k in head_order:
        if k in d:
            out[k] = d[k]
    for k, v in d.items():
        if k not in out:
            out[k] = v
    return out


def transform_inbox_to_resource(content: str) -> str:
    """Strip inbox-only fields (kind / read / read_notes), add resource defaults.
    v2: inbox/ 与 resources/ 同深度，无需 rewrite 附件路径。
    若检测到 v1 legacy 路径 ../../assets/ 仍执行兼容性 rewrite 防止迁移后破图。"""
    fm, body = parse_frontmatter(content)
    fm = {k: v for k, v in fm.items() if k not in INBOX_ONLY_FIELDS}
    for k, default in RESOURCE_DEFAULT_FIELDS.items():
        fm.setdefault(k, default)
    fm = reorder_dict(fm, CANONICAL_RES_FIELDS_HEAD)
    # 兼容 v1 legacy（inbox/sources/ → resources/，深度差 1）
    if LEGACY_ASSETS_REWRITE_RE.search(body):
        body = LEGACY_ASSETS_REWRITE_RE.sub('![[../assets/', body)
    body = body.lstrip('\n')
    return render_frontmatter(fm, '\n\n' + body)


def load_config(target: Path) -> dict:
    cfg_path = target / '.zero' / 'szw-config.json'
    if not cfg_path.exists():
        print(f'ERROR: not an szw Column ({cfg_path} missing)', file=sys.stderr)
        sys.exit(1)
    try:
        return json.loads(cfg_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        print(f'ERROR: szw-config.json parse failed: {e}', file=sys.stderr)
        sys.exit(1)


def slugify(text: str, max_len: int = 50) -> str:
    """ASCII slug：lowercase, dash-separated; non-ASCII strips to '' (caller fallbacks)."""
    s = text.strip().lower()
    s = re.sub(r"[^a-z0-9]+", '-', s)
    s = re.sub(r'-+', '-', s).strip('-')
    return s[:max_len]


def derive_resource_filename(inbox_filename: str, fm: dict) -> tuple[str, list]:
    """Return (new_filename, warnings)."""
    warnings: list = []
    m = FILENAME_RE.match(inbox_filename)
    if m:
        return inbox_filename, warnings

    captured = str(fm.get('captured', '')).strip()
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', captured):
        warnings.append(
            f"captured field invalid or missing: '{captured}'; "
            f"expected YYYY-MM-DD"
        )
    title = str(fm.get('title', '')).strip()
    slug = slugify(title) if title else ''
    if not slug:
        # Fallback to inbox stem (minus extension)
        stem = Path(inbox_filename).stem
        slug = slugify(stem) or 'untitled'
        warnings.append(
            f"could not derive ASCII slug from title; using fallback '{slug}'"
        )
    date_part = captured if re.fullmatch(r'\d{4}-\d{2}-\d{2}', captured) \
        else 'unknown-date'
    return f'{date_part}-{slug}.md', warnings


def collect_legacy_asset_warnings(content: str) -> list:
    """v2: 检测 v1 历史 inbox/sources/ 风格的 ../../assets 引用并 warning。"""
    out: list = []
    for m in re.finditer(r'!\[\[\.\./\.\./assets/[^\]]+\]\]', content):
        out.append(
            f'legacy v1 path detected: {m.group(0)} '
            f'(should be ![[../assets/...]] in v2 flat inbox/)'
        )
    return out


def cmd_plan(args: argparse.Namespace) -> int:
    target = args.target.resolve()
    load_config(target)

    inbox_dir = target / 'inbox'
    if not inbox_dir.is_dir():
        print(f'ERROR: inbox/ not found: {inbox_dir}', file=sys.stderr)
        return 2

    res_dir = target / 'resources'
    existing_resources = (
        {p.name for p in res_dir.glob('*.md')} if res_dir.is_dir() else set()
    )

    to_migrate: list = []
    skipped_read_false: list = []
    skipped_non_source: list = []
    files = sorted(inbox_dir.glob('*.md'))

    has_blocking = False
    for f in files:
        if f.name == 'INDEX.md':
            continue
        rel_inbox = f'inbox/{f.name}'
        try:
            content = f.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError) as e:
            to_migrate.append({
                'inbox_path': rel_inbox,
                'frontmatter': {},
                'frontmatter_warnings': [f'read error: {e}'],
                'proposed_resource_path': None,
                'slug_conflict': False,
                'legacy_asset_warnings': [],
                'blocking': True,
            })
            has_blocking = True
            continue

        fm, _body = parse_frontmatter(content)
        # v2: kind 字段区分 idea/source；migrate 只处理 source（idea 由 /szw-new-article 处理）
        kind = (fm.get('kind') or '').strip().lower()
        if kind and kind != 'source':
            skipped_non_source.append({'path': rel_inbox, 'kind': kind})
            continue
        # 缺 kind 字段视为 source（v1 兼容；v2 应显式标 kind: source）
        if not fm.get('read'):
            skipped_read_false.append(rel_inbox)
            continue

        warnings = [f'missing field: {k}' for k in REQUIRED_FIELDS
                    if not fm.get(k)]
        if not kind:
            warnings.append("v2: missing 'kind: source' (treated as source for back-compat)")
        new_name, fn_warnings = derive_resource_filename(f.name, fm)
        warnings.extend(fn_warnings)
        proposed = f'resources/{new_name}'
        slug_conflict = new_name in existing_resources
        blocking = (
            any('missing field' in w for w in warnings)
            or any('captured field invalid' in w for w in warnings)
            or slug_conflict
        )

        to_migrate.append({
            'inbox_path': rel_inbox,
            'frontmatter': fm,
            'frontmatter_warnings': warnings,
            'proposed_resource_path': proposed,
            'slug_conflict': slug_conflict,
            'legacy_asset_warnings': collect_legacy_asset_warnings(content),
            'blocking': blocking,
        })
        if blocking:
            has_blocking = True

    out = {
        'to_migrate': to_migrate,
        'skipped_read_false': skipped_read_false,
        'skipped_non_source': skipped_non_source,
        'inbox_total_count': len([
            f for f in files if f.name != 'INDEX.md'
        ]),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 3 if has_blocking else 0


def cmd_commit(args: argparse.Namespace) -> int:
    target = args.target.resolve()
    load_config(target)

    inbox_dir = target / 'inbox'
    if not inbox_dir.is_dir():
        print(f'ERROR: inbox/ not found', file=sys.stderr)
        return 2

    raw = sys.stdin.read()
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f'ERROR: stdin JSON parse failed: {e}', file=sys.stderr)
        return 1

    items = plan.get('to_migrate') or []
    if not isinstance(items, list):
        print('ERROR: to_migrate must be a list', file=sys.stderr)
        return 1

    # Pre-flight: any blocking items?
    blocking = [it for it in items if it.get('blocking')]
    if blocking:
        print(
            f'ERROR: {len(blocking)} item(s) blocked; '
            f'fix frontmatter and re-run plan',
            file=sys.stderr,
        )
        return 3

    migrated: list = []
    rolled_back: list = []
    errors: list = []

    res_dir = target / 'resources'
    if not args.dry_run:
        res_dir.mkdir(parents=True, exist_ok=True)

    for it in items:
        inbox_rel = it.get('inbox_path', '')
        proposed = it.get('proposed_resource_path', '')
        # v2: inbox/ 平铺；兼容 v1 历史 plan 仍写 inbox/sources/
        valid_inbox_prefix = (
            inbox_rel.startswith('inbox/') and not inbox_rel.startswith('inbox/sources/')
        ) or inbox_rel.startswith('inbox/sources/')
        if not valid_inbox_prefix or not proposed.startswith('resources/'):
            errors.append({
                'inbox_path': inbox_rel,
                'reason': 'invalid path in plan',
            })
            continue

        inbox_abs = target / inbox_rel
        res_abs = target / proposed

        if not inbox_abs.is_file():
            errors.append({
                'inbox_path': inbox_rel,
                'reason': 'inbox file missing (already migrated?)',
            })
            continue

        if res_abs.exists():
            errors.append({
                'inbox_path': inbox_rel,
                'reason': f'resource already exists: {proposed}',
            })
            continue

        try:
            content = inbox_abs.read_text(encoding='utf-8')
            rewritten = transform_inbox_to_resource(content)
            if args.dry_run:
                migrated.append({
                    'from': inbox_rel,
                    'to': proposed,
                    'legacy_asset_warnings': len(it.get('legacy_asset_warnings', [])),
                })
                continue

            # Step 4: write resource
            res_abs.write_text(rewritten, encoding='utf-8')

            # Step 5: delete inbox
            try:
                inbox_abs.unlink()
            except OSError as e:
                # Rollback step 4
                try:
                    res_abs.unlink()
                except OSError:
                    pass
                rolled_back.append(proposed)
                errors.append({
                    'inbox_path': inbox_rel,
                    'reason': f'failed to delete inbox: {e}',
                })
                continue

            migrated.append({
                'from': inbox_rel,
                'to': proposed,
                'legacy_asset_warnings': len(it.get('legacy_asset_warnings', [])),
            })
        except (OSError, UnicodeDecodeError) as e:
            # Rollback if resource was written
            if res_abs.exists() and not args.dry_run:
                try:
                    res_abs.unlink()
                    rolled_back.append(proposed)
                except OSError:
                    pass
            errors.append({
                'inbox_path': inbox_rel,
                'reason': str(e),
            })

    out = {
        'migrated': migrated,
        'rolled_back': rolled_back,
        'errors': errors,
        'dry_run': args.dry_run,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))

    return 4 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='cmd', required=True)

    pp = sub.add_parser('plan', help='Scan inbox/, output migration plan (kind: source + read=true only)')
    pp.add_argument('--target', type=Path, default=Path.cwd())

    pc = sub.add_parser('commit',
                        help='Execute migration from stdin plan JSON')
    pc.add_argument('--target', type=Path, default=Path.cwd())
    pc.add_argument('--dry-run', action='store_true')

    args = parser.parse_args()
    if args.cmd == 'plan':
        return cmd_plan(args)
    if args.cmd == 'commit':
        return cmd_commit(args)
    return 1


if __name__ == '__main__':
    sys.exit(main())
