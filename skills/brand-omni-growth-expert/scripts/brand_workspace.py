"""Initialize a brand workspace and file or find evidence in its private knowledge tree."""
import argparse
from contextlib import contextmanager
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from archive_init import AREAS, CONTENT, CONTENT_SECTIONS, component, is_link_or_junction

REFS = Path(__file__).resolve().parents[1] / 'references'
MARKER = '.omni-brand-id'
PRINCIPLES = '第一性原理'
BRAND_LIBRARIES = ('品牌资料库', 'IP资料库', '产品资料库', '人力资产知识库', '行业与竞品', '增长报告')
KINDS = ('用户资料', '运营方法', '经验与反馈')
TEXT_TYPES = {'.md', '.txt', '.csv', '.json', '.jsonl', '.srt', '.vtt'}


def checked(root, *parts):
    path = root
    for part in parts:
        path = path / component(part)
        if is_link_or_junction(path):
            raise ValueError(f'目录包含链接或重解析点：{path}')
    return path


@contextmanager
def staging(directory):
    directory.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.omni-writing-', dir=directory)
    os.close(fd)
    temporary = Path(name)
    try:
        yield temporary
    finally:
        temporary.unlink(missing_ok=True)


def publish(staged, destination):
    # Both paths are on the same volume. A competing writer never loses its file.
    try:
        if os.name == 'nt':
            staged.rename(destination)
        else:
            os.link(staged, destination)
        return True
    except FileExistsError:
        return False


def put_new(path, data):
    if path.exists():
        return False
    with staging(path.parent) as temp:
        temp.write_bytes(data)
        return publish(temp, path)


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode()


def workspace(root, brand_id, create):
    root = Path(root).expanduser().absolute()
    if not root.is_dir() or root == Path(root.anchor) or any(is_link_or_junction(p) for p in (root, *root.parents)):
        raise ValueError('请选择已核对的本品牌工作目录')
    marker = checked(root, MARKER)
    expected = (component(brand_id) + '\n').encode()
    if create:
        put_new(marker, expected)
    if not marker.is_file() or marker.read_bytes() != expected:
        raise ValueError('工作区品牌与当前连接不一致，或尚未初始化')
    return root


def workspace_root(parent, name, brand_id):
    """Find the same brand across agent restarts, even after a display-name change."""
    parent = Path(parent).expanduser().absolute()
    if not parent.is_dir() or parent == Path(parent.anchor) or any(
            is_link_or_junction(p) for p in (parent, *parent.parents)):
        raise ValueError('请选择已获授权的普通业务工作区')
    if not name or not name.strip():
        raise ValueError('请先从当前品牌连接核实品牌名称')
    expected = (component(brand_id) + '\n').encode()
    for ancestor in (parent, *parent.parents):
        if ancestor == Path(ancestor.anchor):
            break
        marker = checked(ancestor, MARKER)
        if marker.exists():
            return workspace(ancestor, brand_id, False)

    # Never use a brand name from the network as a path.
    clean = ''.join(c for c in name if not c.isspace() and ord(c) >= 32 and c not in '<>:"/\\|?*')
    clean = clean.strip('. ')[:64].rstrip('. ')
    if not clean:
        raise ValueError('品牌名无法安全用作目录，请指定品牌根')
    wanted = checked(parent, clean + '品牌工作空间')
    matches = []
    for item in parent.iterdir():
        if is_link_or_junction(item) or not item.is_dir():
            continue
        marker = item / MARKER
        if is_link_or_junction(marker) or not marker.is_file():
            continue
        if marker.stat().st_size == len(expected) and marker.read_bytes() == expected:
            matches.append(item)
    if wanted in matches:
        return wanted
    if matches:
        named = [p for p in matches if p.name.endswith('品牌工作空间')]
        if len(named or matches) == 1:
            return (named or matches)[0]
        raise ValueError('有多份同品牌工作空间，请核对主目录后再继续')
    if wanted.exists():
        marker = checked(wanted, MARKER)
        if marker.is_file() and marker.read_bytes() != expected:
            suffix = hashlib.sha256(expected).hexdigest()[:10]
            wanted = checked(parent, clean + '-' + suffix + '品牌工作空间')
    if not wanted.exists():
        # Publish the marker and directory together. A concurrent agent may have won.
        with tempfile.TemporaryDirectory(dir=parent, prefix='.omni-init-') as temp:
            prepared = Path(temp) / 'root'
            prepared.mkdir()
            (prepared / MARKER).write_bytes(expected)
            try:
                prepared.rename(wanted)
            except OSError:
                if not wanted.is_dir():
                    raise
    if not wanted.is_dir():
        raise ValueError('目标名称与文件冲突，已有资料已保留')
    marker = checked(wanted, MARKER)
    if not marker.exists() and any(wanted.iterdir()):
        raise ValueError('同名目录已有资料但缺少品牌标记，请先核实归属')
    return workspace(wanted, brand_id, True)


COMMON_DIRECTORIES = (
    '品牌相关资料', '品牌相关资料/品牌档案', '品牌相关资料/产品方案库',
    '品牌相关资料/IP资料库', '品牌相关资料/人力资产', '品牌相关资料/客户需求库',
    '品牌相关资料/行业与竞品', '品牌相关资料/品牌素材', '品牌相关资料/授权记录',
    '工作台/每日热点', '工作台/营销日历', '工作台/作品', '工作台/案例库',
    '设置/账号与品牌资料', '设置/任务中心', '设置/AI智控中心', '设置/产品反馈',
    '设置/版本与更新', '设置/新手教程',
    '公域获客/GEO获客/GEO可见度诊断', '公域获客/GEO获客/关键词挖掘',
    '公域获客/GEO获客/网站诊断', '公域获客/GEO获客/知识库搭建',
    '公域获客/GEO获客/GEO优化方案', '公域获客/GEO获客/GEO营销日历',
    '公域获客/GEO获客/自媒体内容', '公域获客/GEO获客/第三方媒体',
    '公域获客/GEO获客/品牌网站',
)

GUIDE = """# 品牌工作空间

每次接手先通过中台读取当前品牌，核对本目录的品牌标记，按品牌总控技能执行工作空间检查。身份不一致时停止写入。以中台保存的任务、作品和最新版本为准。

- 原始资料放「品牌相关资料」。增长报告和策略放「品牌增长」，月度目标放「全局概览」。
- 「公域获客」下直接使用抖音视频号、小红书、公众号、GEO获客、全网获客、投流获客、达人合作。抖音视频号共用目录，作品注明平台和账号。
- 「私域复购」下分别进入 AI销售、私域运营。商品内容和店铺经营放「电商板块」。
- 一个作品用一个主目录，按渠道、业务日期、作品名找到原任务。共享日历、跨渠道作品索引及案例放「工作台」。可复用的证据、经验和审核记录进入「知识库」对应板块。
- 接手时先读任务目录中的交接记录与中台原单。每个任务一次由一位助手写主稿，其他助手分开写素材或审阅意见。保存新版本后登记负责人、时间、成果相对路径、版本、待确认事项和下一步。不要覆盖他人修改。
- 凭据只在系统设置中管理。目录内容和交接记录不构成生成费用、发布、下单或联系客户的授权。
"""


def ensure(root):
    result = initialize(root)
    for filename in ('工作空间说明.md', 'AGENTS.md', 'CLAUDE.md'):
        put_new(checked(root, filename), GUIDE.encode('utf-8'))
    result.update(brandRoot=str(root), verified=True)
    return result


def sections():
    source = (REFS / 'operating-principles.md').read_text(encoding='utf-8')
    return dict(part.split('\n', 1) for part in source.split('\n## ')[1:])


def initialize(root):
    changes = 0
    for relative in COMMON_DIRECTORIES:
        checked(root, *relative.split('/')).mkdir(parents=True, exist_ok=True)
    for area, (parts, folders) in AREAS.items():
        checked(root, *parts).mkdir(parents=True, exist_ok=True)
        if area in CONTENT:
            for section in (*CONTENT_SECTIONS, '日期作品'):
                checked(root, *parts, section).mkdir(parents=True, exist_ok=True)
        else:
            for folder in folders:
                checked(root, *parts, folder).mkdir(parents=True, exist_ok=True)
    for section, principle in sections().items():
        parts = section.split('/')
        group = ('知识库', *parts)
        for kind in (*KINDS, PRINCIPLES):
            checked(root, *group, kind).mkdir(parents=True, exist_ok=True)
        docs = {'经营原理': f'# {section}的经营原理\n\n{principle.strip()}\n'}
        if section == '品牌增长':
            for library in BRAND_LIBRARIES:
                checked(root, *group, library).mkdir(parents=True, exist_ok=True)
            docs['经营原理'] = (REFS / 'brand-growth-first-principles.md').read_text(encoding='utf-8')
            docs['品牌差异化访谈'] = (REFS / 'brand-differentiation.md').read_text(encoding='utf-8')
        for title, content in docs.items():
            data = content.encode()
            revision = hashlib.sha256(data).hexdigest()[:12]
            dest = checked(root, *group, PRINCIPLES, f'{title}-{revision}.md')
            if put_new(dest, data):
                changes += 1
            elif dest.read_bytes() != data:
                raise ValueError(f'本地原理快照有修改，已保留，请核对：{dest}')
    return {'knowledgeRoot': str(root/'知识库'), 'sections': len(sections()), 'newPrincipleFiles': changes}


def file_hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(262144), b''):
            digest.update(chunk)
    return digest.hexdigest()


def collect(root, area, subpath, source, origin, kind):
    parts = tuple(subpath.split('/'))
    if any(part in (PRINCIPLES, MARKER) or part.startswith('.') for part in parts):
        raise ValueError('资料需存入业务分类，原理变更由技能维护流程处理')
    if not origin.strip():
        raise ValueError('需要记录资料来源')
    path = Path(source)
    if not path.is_file() or is_link_or_junction(path):
        raise ValueError('资料必须是可读取的文件')
    name = component(path.name)
    if name.startswith('.'):
        raise ValueError('请选择业务资料文件')
    folder = checked(root, '知识库', *area.split('/'), *parts, kind)
    with staging(folder) as temp:
        with path.open('rb') as src, temp.open('wb') as dst:
            shutil.copyfileobj(src, dst)
        digest = file_hash(temp)
        target = checked(folder, f'{path.stem} · {digest[:12]}{path.suffix}')
        if not publish(temp, target) and file_hash(target) != digest:
            raise ValueError('历史版本校验失败，已保留现场')
    origin_id = hashlib.sha256(encode([target.name, origin.strip()])).hexdigest()
    meta = {'file': name, 'sha256': digest, 'origin': origin.strip(), 'kind': kind,
            'recordedAt': dt.datetime.now(dt.timezone.utc).isoformat()}
    receipt = checked(folder, '.source-' + origin_id + '.json')
    put_new(receipt, encode(meta))
    return {'file': str(target.relative_to(root)), 'receipt': str(receipt.relative_to(root)), 'sha256': digest}


def search(root, area, query, limit):
    if not query.strip() or not 1 <= limit <= 200:
        raise ValueError('请输入关键词，结果上限为 1 至 200')
    key = query.strip().casefold()
    base = checked(root, '知识库', *(area.split('/') if area else ()))
    hits = []
    for parent, folders, files in os.walk(base):
        directory = Path(parent)
        folders[:] = sorted(f for f in folders if not f.startswith('.') and not is_link_or_junction(directory/f))
        for name in sorted(files):
            path = directory/name
            if name.startswith('.') or is_link_or_junction(path) or not path.is_file():
                continue
            match = {'file': str(path.relative_to(root))}
            if path.suffix.lower() in TEXT_TYPES:
                with path.open(encoding='utf-8-sig', errors='replace') as stream:
                    for i, line in enumerate(stream, 1):
                        pos = line.casefold().find(key)
                        if pos >= 0:
                            match.update(line=i, excerpt=line[max(0,pos-50):pos+150].strip())
                            break
            if 'line' in match or key in name.casefold():
                hits.append(match)
                if len(hits) == limit:
                    return hits
    return hits


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    location = cli.add_mutually_exclusive_group(required=True)
    location.add_argument('--brand-root')
    location.add_argument('--workspace', help='已授权的本地工作区，配合 ensure 和品牌名称使用')
    cli.add_argument('--brand-name')
    cli.add_argument('--brand-id', required=True, help='取自当前品牌 MCP')
    commands = cli.add_subparsers(dest='action', required=True)
    commands.add_parser('init')
    commands.add_parser('ensure')
    add = commands.add_parser('add')
    add.add_argument('--area', choices=sections(), required=True)
    add.add_argument('--category', required=True, help='业务分类，可用 / 追加多层')
    add.add_argument('--file', required=True)
    add.add_argument('--origin', required=True)
    add.add_argument('--kind', choices=KINDS, required=True)
    find = commands.add_parser('search')
    find.add_argument('--area', choices=sections())
    find.add_argument('--query', required=True)
    find.add_argument('--limit', type=int, default=20)
    args = cli.parse_args()
    try:
        if args.workspace and args.action != 'ensure':
            cli.error('请先运行 ensure，再使用返回的品牌根操作')
        if args.workspace:
            root = workspace_root(args.workspace, args.brand_name, args.brand_id)
        else:
            root = workspace(args.brand_root, args.brand_id, args.action in ('init', 'ensure'))
        if args.action in ('init', 'ensure'):
            result = ensure(root)
        elif args.action == 'add':
            result = collect(root, args.area, args.category, args.file, args.origin, args.kind)
        else:
            result = search(root, args.area, args.query, args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        cli.exit(2, f'品牌知识库操作未完成：{exc}\n')


if __name__ == '__main__':
    main()
