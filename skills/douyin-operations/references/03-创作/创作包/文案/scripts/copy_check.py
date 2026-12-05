#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""短视频口播 / 旁白 / 小红书笔记文案自查脚本。

检查项：字数与预估时长、前 3 秒钩子强度、句长节奏、书面语、极限词/违禁词、话题标签。
输出 0-100 分与逐项修改建议；总分低于 --min-score（默认 85）时以退出码 1 结束。

合规项同时使用本脚本内置的写稿词表和创作一「违禁词检查」的词表
（../../检查/scripts/precheck_scan.py 与 precheck_terms.json）：必改候选计为 [禁用]，复核计为 [慎用]。
命中只是写稿阶段的线索，发布前仍按《违禁词检查》逐平台判定。

来源与授权：改编自「抖音爆款文案」（douyin-viral-script 1.1.0，WorkBuddy 技能市场）
的 scripts/check_copy.py；用户于 2026-12-05 确认授权本系统完整使用。
本库改动：增加 --platform、--voiceover、--non-commercial、--industry，接入违禁词检查词表，
详见 ../参考/来源说明.md。

用法：
    python copy_check.py 文案.txt
    python copy_check.py 文案.txt --json
    python copy_check.py -                 # 从 stdin 读
    python copy_check.py 文案.txt --min-score 90
    python copy_check.py 改后.txt --compare 改前.txt   # 改稿前后对比
    python copy_check.py 笔记.txt --platform xiaohongshu
    python copy_check.py 旁白.txt --voiceover          # 旁白按 4 字/秒估算
    python copy_check.py 文案.txt --industry medical,cosmetics
"""

import argparse
import importlib.util
import json
import os
import re
import statistics
import sys
import unicodedata

# Windows 控制台默认 GBK，强制 UTF-8 以免中文/符号输出报错
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

WORDS_PER_SECOND = 4.5

# ---------------------------------------------------------------- 词库

# 禁用级：绝对化用语、功效承诺、收益承诺、站外导流、诱导互动
HARD_WORDS = {
    "全网最": "改成具体对比或价格锚点",
    "史上最": "删掉，改给具体事实",
    "全国最": "改成范围限定：我接触过的里面",
    "全球最": "删掉，改给可验证的数字",
    "销量第一": "改成：这个品类里卖得比较靠前的",
    "排名第一": "改成：目前排在前面的",
    "行业第一": "改成：我看到的几个里比较靠前",
    "全国第一": "删掉，不给排名结论",
    "世界第一": "删掉，不给排名结论",
    "第一品牌": "改成品牌名，不给名次",
    "国家级": "删掉，改用资质名称",
    "世界级": "改成具体标准或认证",
    "顶级": "改成具体材质/参数",
    "顶尖": "改成具体水平描述",
    "极致": "改成具体表现",
    "唯一": "改成：我目前只找到这一个",
    "独家": "改成：这个渠道先给我的",
    "王牌": "删掉",
    "史无前例": "删掉",
    "万能": "改成：能解决这几个场景",
    "100%": "改成具体比例或样本数",
    "百分之百": "改成具体比例或样本数",
    "绝对": "改成：我这边没出现过",
    "保证": "改成：我尽量 / 我的经验是",
    "永久": "改成：目前一直有效",
    "终身": "改成：长期可用",
    "根治": "删掉，不做疗效承诺",
    "彻底解决": "改成：我这边的两个问题解决了",
    "药到病除": "删掉",
    "无副作用": "删掉，不做安全性承诺",
    "零风险": "删掉，改给风险提示",
    "稳赚": "删掉，改为不构成投资建议",
    "保本": "删掉，改给风险提示",
    "暴富": "删掉",
    "躺赚": "删掉",
    "必涨": "改成：我看好的理由是…市场不一定按我想的走",
    "包治": "删掉",
    "治愈": "不要做疗效表述，让观众问医生",
    "治疗": "不要做疗效表述，让观众问医生",
    "抗癌": "删掉",
    "降血压": "删掉，不做身体指标承诺",
    "降血糖": "删掉，不做身体指标承诺",
    "排毒": "改成：我自己感觉轻松一些（个人体验）",
    "七天见效": "删掉，改给真实周期和个体差异",
    "三天瘦": "删掉，改给真实周期和个体差异",
    "减肥神器": "删掉，改成具体用法",
    "加微信": "删掉，站外导流违规",
    "私信领取": "改成：评论区留言，我在评论区回",
    "扫码进群": "删掉，站外导流违规",
    "点赞过万": "删掉，禁止用利益换互动",
    "不转不是": "删掉，道德绑架违规",
    "评论区扣": "改成提问式引导：你是哪一种？",
}

# 慎用级：可能构成绝对化或低质标题
SOFT_WORDS = {
    "最好": "确认语境；若是「最好用」需改成具体对比",
    "最快": "改成具体耗时",
    "最强": "改成具体表现",
    "最大": "改成具体尺寸/数量",
    "最便宜": "改成具体价格对比",
    "超值": "改成具体便宜多少",
    "神器": "改成具体解决了什么问题",
    "天花板": "改成具体水平描述",
    "吊打": "改成具体差异",
    "碾压": "改成具体差异",
    "秒杀": "改成具体差异",
    "闭眼入": "改成适用人群和条件",
    "无脑冲": "改成适用人群和条件",
    "震惊": "删掉，低质标题词",
    "必看": "删掉，低质标题词",
    "速看": "删掉，低质标题词",
}

# 书面语 → 口语替换
WRITTEN_WORDS = {
    "因此": "所以",
    "然而": "但是",
    "综上所述": "说白了",
    "鉴于": "因为",
    "此外": "还有",
    "与此同时": "同时",
    "值得注意的是": "注意",
    "不可否认": "确实",
    "换言之": "也就是说",
    "从而": "这样",
    "倘若": "如果",
    "众所周知": "大家都知道",
    "毋庸置疑": "不用怀疑",
    "进行": "做",
    "具备": "有",
    "呈现出": "显得",
    "首先": "第一",
    "其次": "第二",
}

FORBIDDEN_OPENINGS = [
    "大家好", "各位好", "家人们", "宝宝们",
    "今天给大家", "今天想跟大家", "今天聊聊", "今天我们来聊",
    "最近很多", "很多粉丝问我", "先自我介绍一下", "在开始之前",
]

HOOK_SIGNALS = [
    ("具体数字", r"\d|[二三四五六七八九十百千万零两]\s*[个页步句次年月天周点块万人条种遍分秒号杯件]|一\s*[页步句次年月天周点块人条种遍分秒号杯件]"),
    ("第二人称", r"你"),
    ("疑问/否定", r"[？?]|为什么|怎么|凭什么|是不是|有没有|多少|哪一|千万别|不要|别再|别把|别急|别买|别做|别信|错了|真相|其实|根本|并不|不是|反过来|删掉|先停|没人"),
    ("结果前置", r"先说结论|结论是|答案是|直接说|我(建议|选|用|把)|结果"),
    ("明确立场", r"不同意|不认同|我劝|别信|反着来|恰恰相反|都错了|其实不是|真相是"),
]

PUNCT = set("，。！？、；：“”‘’（）《》…—·,.!?;:\"'()<>[]{}【】~～ \t\r\n-—|")


# ---------------------------------------------------------------- 违禁词检查词表

PRECHECK_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "..", "检查", "scripts", "precheck_scan.py")
_PRECHECK = None


def load_precheck():
    """加载创作一「违禁词检查」的扫描模块；找不到时返回 None，只用内置词表。"""
    global _PRECHECK
    if _PRECHECK is None:
        _PRECHECK = False
        if os.path.isfile(PRECHECK_SCRIPT):
            try:
                spec = importlib.util.spec_from_file_location("precheck_scan", PRECHECK_SCRIPT)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                _PRECHECK = mod
            except Exception:
                _PRECHECK = False
    return _PRECHECK or None


OPTIONS = {"commercial": True, "industries": (), "platforms": (), "use_precheck": True}

PLATFORM_TAGS = {
    # 平台: (最佳下限, 最佳上限)
    "douyin": (3, 5),
    "shipinhao": (1, 3),
    "xiaohongshu": (5, 10),
}
PLATFORM_ALIASES = {"抖音": "douyin", "视频号": "shipinhao", "小红书": "xiaohongshu",
                    "dy": "douyin", "sph": "shipinhao", "xhs": "xiaohongshu"}


# ---------------------------------------------------------------- 解析

def read_text(path):
    if path == "-":
        return sys.stdin.read()
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


TIME_MARK = re.compile(r"^\s*[\[【][^\]】]{1,14}[\]】]\s*")
HEADING = re.compile(r"^\s*#{1,6}\s")
ONLY_TAGS = re.compile(r"^\s*(#[^\s#]+\s*)+$")
TABLE_ROW = re.compile(r"^\s*\|")
LABEL_MD = re.compile(r"^#{2,6}\s*(.{1,16}?)\s*$")
LABEL_BOLD = re.compile(r"^\*\*(.{1,16}?)\*\*\s*[：:]?\s*$")
LABEL_INLINE = re.compile(r"^\*\*(.{1,16}?)\*\*\s*[：:]\s*(.*)$")

BODY_LABELS = ("正文", "口播")
SKIP_LABELS = ("标题", "标签", "选题", "自查", "封面", "评论区", "拆解", "评分", "备注")


def split_sections(lines):
    """按 **标签** 或 ## 小标题切分，返回 [(label, [lines])]。"""
    sections = []
    label, buf = None, []

    def flush():
        if buf:
            sections.append((label, buf[:]))

    for raw in lines:
        line = raw.strip()
        m = LABEL_MD.match(line) or LABEL_BOLD.match(line)
        if m:
            flush()
            label, buf = m.group(1).strip(), []
            continue
        m = LABEL_INLINE.match(line)
        if m:
            flush()
            label = m.group(1).strip()
            rest = m.group(2).strip()
            buf = [rest] if rest else []
            continue
        buf.append(line)
    flush()
    return sections


def extract_body(text):
    """只保留口播正文：优先取「正文/口播」区块，否则取全部非元信息行。"""
    raw_lines = [ln for ln in text.splitlines() if ln.strip()]
    sections = split_sections(raw_lines)

    body_sections = [s for s in sections
                     if s[0] and any(k in s[0] for k in BODY_LABELS)]
    if not body_sections:
        body_sections = [s for s in sections
                         if not (s[0] and any(k in s[0] for k in SKIP_LABELS))]

    lines = []
    for _, block in body_sections:
        for raw in block:
            line = raw.strip()
            if not line:
                continue
            if HEADING.match(line) or ONLY_TAGS.match(line) or TABLE_ROW.match(line):
                continue
            line = line.lstrip("> ").strip()
            line = TIME_MARK.sub("", line)
            if not line:
                continue
            lines.append(line)
    return lines


def split_sentences(lines):
    out = []
    for line in lines:
        for seg in re.split(r"[。！？!?…；;\n]+", line):
            seg = seg.strip().strip("*「」 ")
            if seg:
                out.append(seg)
    return out


def visible_len(s):
    return sum(1 for ch in s if ch not in PUNCT)


def find_hits(text, table):
    hits = []
    for word, tip in table.items():
        start = 0
        while True:
            i = text.find(word, start)
            if i < 0:
                break
            ctx = text[max(0, i - 9): i + len(word) + 9].replace("\n", " ")
            hits.append({"word": word, "context": ctx, "tip": tip, "pos": i})
            start = i + len(word)
    return hits


def _overlaps(a, b):
    return a["pos"] < b["pos"] + len(b["word"]) and b["pos"] < a["pos"] + len(a["word"])


def compliance_hits(text):
    """内置词表 + 违禁词检查词表，按位置去重：同一处既算禁用又算慎用时只记禁用。"""
    hard = find_hits(text, HARD_WORDS)
    soft = find_hits(text, SOFT_WORDS)
    mod = load_precheck() if OPTIONS["use_precheck"] else None
    if mod is not None:
        try:
            res = mod.scan(text, commercial=OPTIONS["commercial"],
                           industries=OPTIONS["industries"], platforms=OPTIONS["platforms"])
            for h in res.get("hits", []):
                item = {"word": h.get("term", ""), "context": h.get("context", ""),
                        "tip": (h.get("tip") or "") + ("（%s）" % h["rule"] if h.get("rule") else ""),
                        "pos": h.get("start", 0)}
                if h.get("level") == "必改候选":
                    hard.append(item)
                elif h.get("level") == "复核":
                    soft.append(item)
        except Exception:
            pass

    def dedupe(items):
        items = sorted(items, key=lambda x: (x["pos"], -len(x["word"])))
        kept = []
        for it in items:
            if any(_overlaps(it, k) for k in kept):
                continue
            kept.append(it)
        return kept

    hard = dedupe(hard)
    soft = [h for h in dedupe(soft) if not any(_overlaps(h, k) for k in hard)]
    return hard, soft


# ---------------------------------------------------------------- 评分

def score(text, body_lines):
    body = "".join(body_lines)
    sentences = split_sentences(body_lines)
    chars = visible_len(body)
    duration = chars / WORDS_PER_SECOND

    # --- 钩子
    hook = sentences[0] if sentences else ""
    hook_notes = []
    hook_score = 0
    hit_signals = []
    for name, pat in HOOK_SIGNALS:
        if re.search(pat, hook):
            hit_signals.append(name)
            hook_score += 6
    hook_score = min(24, hook_score)
    hlen = visible_len(hook)
    if hlen <= 20:
        hook_score += 1
    if hlen <= 12:
        hook_score += 3
    if hlen > 28:
        hook_score = max(0, hook_score - 3)
        hook_notes.append("首句 %d 字，偏长，压到 20 字以内" % hlen)

    fatal_hook = ""
    for bad in FORBIDDEN_OPENINGS:
        if bad in hook:
            fatal_hook = bad
            hook_score = min(hook_score, 3)
            hook_notes.append("开场命中禁用句式「%s」，必须重写" % bad)
            break
    if len(hit_signals) < 2 and not fatal_hook:
        hook_notes.append("钩子只命中 %d 类信号（具体数字/第二人称/疑问否定/结果前置/明确立场），至少需要 2 类"
                          % len(hit_signals))
    hook_score = max(0, min(25, hook_score))

    # --- 节奏
    real = [s for s in sentences if visible_len(s) >= 4]
    over = [s for s in real if visible_len(s) > 25]
    avg_len = statistics.mean([visible_len(s) for s in real]) if real else 0
    rhythm_score = 20 - min(14, len(over) * 4)
    if avg_len >= 22:
        rhythm_score -= 4
    rhythm_score = max(0, rhythm_score)

    # --- 口语化
    written_hits = find_hits(body, WRITTEN_WORDS)
    soft_written = {"进行", "具备", "呈现出", "首先", "其次"}
    penalty = sum(1.5 if h["word"] in soft_written else 4 for h in written_hits)
    oral_score = max(0, 20 - int(round(penalty)))

    # --- 合规
    hard, soft = compliance_hits(text)
    compliance_score = max(0, 25 - 8 * len(hard) - 2 * len(soft))

    # --- 标签
    tags = []
    for t in re.findall(r"#[^\s#，。！？、]+", text):
        if t not in tags:
            tags.append(t)
    n = len(tags)
    plat = OPTIONS["platforms"][0] if OPTIONS["platforms"] else "douyin"
    lo, hi = PLATFORM_TAGS.get(plat, (3, 5))
    if lo <= n <= hi:
        tag_score = 10
    elif n >= 1 and (lo - 2 <= n < lo or hi < n <= hi + 3):
        tag_score = 6
    elif n == 0:
        tag_score = 2
    else:
        tag_score = 4

    total = hook_score + rhythm_score + oral_score + compliance_score + tag_score
    if total >= 85:
        grade, verdict = "✅", "可发"
    elif total >= 70:
        grade, verdict = "🟡", "微调后发"
    else:
        grade, verdict = "🔴", "建议重写"

    return {
        "chars": chars,
        "duration": round(duration, 1),
        "words_per_second": WORDS_PER_SECOND,
        "platform": OPTIONS["platforms"][0] if OPTIONS["platforms"] else "douyin",
        "precheck_terms": bool(load_precheck()) if OPTIONS["use_precheck"] else False,
        "sentences": len(sentences),
        "avg_len": round(avg_len, 1),
        "over_long": [{"text": s, "len": visible_len(s)} for s in over][:5],
        "over_count": len(over),
        "hook": hook,
        "hook_signals": hit_signals,
        "hook_notes": hook_notes,
        "hook_score": hook_score,
        "rhythm_score": rhythm_score,
        "oral_score": oral_score,
        "written_hits": written_hits,
        "compliance_score": compliance_score,
        "hard_hits": hard,
        "soft_hits": soft,
        "tags": tags,
        "tag_score": tag_score,
        "total": total,
        "grade": grade,
        "verdict": verdict,
    }


# ---------------------------------------------------------------- 输出

def print_report(r, min_score):
    line = "─" * 46
    print("🎬 文案自查（%s）" % r["platform"])
    print(line)
    print("字数 %d 字 · 预估 %.1f 秒（语速 %.1f 字/秒）" % (r["chars"], r["duration"], WORDS_PER_SECOND))
    print("句数 %d · 平均 %.1f 字/句 · 超长句 %d 处" % (r["sentences"], r["avg_len"], r["over_count"]))
    print()

    print("🪝 钩子  %d/25" % r["hook_score"])
    if r["hook"]:
        print("   「%s」" % r["hook"][:40])
    if r["hook_signals"]:
        print("   ✓ 命中：%s" % " / ".join(r["hook_signals"]))
    for note in r["hook_notes"]:
        print("   ! %s" % note)
    print()

    print("⏱ 节奏  %d/20" % r["rhythm_score"])
    if r["over_count"] == 0:
        print("   ✓ 无超过 25 字的长句")
    else:
        for item in r["over_long"]:
            print("   ! %d 字：%s" % (item["len"], item["text"][:34]))
        if r["over_count"] > len(r["over_long"]):
            print("   ! 另有 %d 处长句未列出" % (r["over_count"] - len(r["over_long"])))
    print()

    print("🗣 口语化  %d/20" % r["oral_score"])
    if not r["written_hits"]:
        print("   ✓ 无书面语连接词")
    for h in r["written_hits"][:6]:
        print("   ! 「%s」→ 改成「%s」" % (h["word"], WRITTEN_WORDS[h["word"]]))
    print()

    print("🚦 合规  %d/25" % r["compliance_score"])
    if not r["hard_hits"] and not r["soft_hits"]:
        print("   ✓ 无极限词/违禁词（%s）" % ("含违禁词检查词表" if r["precheck_terms"] else "仅内置词表"))
    for h in r["hard_hits"][:8]:
        print("   ✗ [禁用] 「%s」… %s" % (h["word"], h["tip"]))
    for h in r["soft_hits"][:6]:
        print("   ! [慎用] 「%s」… %s" % (h["word"], h["tip"]))
    print()

    print("🏷 标签  %d/10" % r["tag_score"])
    if r["tags"]:
        print("   %d 个：%s" % (len(r["tags"]), " ".join(r["tags"][:8])))
    else:
        lo, hi = PLATFORM_TAGS.get(r["platform"], (3, 5))
        print("   ! 未检测到话题标签，建议 %d-%d 个" % (lo, hi))
    print()

    print(line)
    print("%s 总分 %d / 100   %s" % (r["grade"], r["total"], r["verdict"]))
    if r["total"] < min_score:
        print("   低于交付线 %d，先改再交。" % min_score)
    else:
        print("   达到交付线 %d。" % min_score)


def _disp_width(s):
    return sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in s)


def _pad(s, width):
    return s + " " * max(0, width - _disp_width(s))


def _signed(v):
    if isinstance(v, float):
        v = round(v, 1)
    if v > 0:
        return "+%s" % v
    return "%s" % v


def print_compare(before, after, min_score):
    print("🔄 改稿前后对比")
    print("─" * 44)
    rows = [
        ("总分", "%d/100" % before["total"], "%d/100" % after["total"], after["total"] - before["total"]),
        ("钩子", "%d/25" % before["hook_score"], "%d/25" % after["hook_score"], after["hook_score"] - before["hook_score"]),
        ("节奏", "%d/20" % before["rhythm_score"], "%d/20" % after["rhythm_score"], after["rhythm_score"] - before["rhythm_score"]),
        ("口语化", "%d/20" % before["oral_score"], "%d/20" % after["oral_score"], after["oral_score"] - before["oral_score"]),
        ("合规", "%d/25" % before["compliance_score"], "%d/25" % after["compliance_score"], after["compliance_score"] - before["compliance_score"]),
        ("标签", "%d/10" % before["tag_score"], "%d/10" % after["tag_score"], after["tag_score"] - before["tag_score"]),
        ("字数", "%d" % before["chars"], "%d" % after["chars"], after["chars"] - before["chars"]),
        ("预估时长", "%.1fs" % before["duration"], "%.1fs" % after["duration"], round(after["duration"] - before["duration"], 1)),
    ]
    print(_pad("项目", 10) + _pad("改前", 10) + _pad("改后", 10) + "变化")
    for name, ov, nv, delta in rows:
        mark = ""
        if name == "总分":
            mark = "  ✅" if after["total"] >= min_score else "  ⚠️"
        print(_pad(name, 10) + _pad(ov, 10) + _pad(nv, 10) + _signed(delta) + mark)
    print("─" * 44)

    diff = after["total"] - before["total"]
    if diff > 0:
        print("总分提升 %d 分。" % diff)
    elif diff == 0:
        print("总分没变，检查主症是否改偏了。")
    else:
        print("总分下降 %d 分，回退上一次改动。" % abs(diff))

    if after["hard_hits"]:
        print("\n仍有禁用词，必须改完才能发：")
        for h in after["hard_hits"][:6]:
            print("  ✗ 「%s」… %s" % (h["word"], h["tip"]))
    if after["over_count"]:
        print("\n仍有 %d 处超 25 字长句。" % after["over_count"])
    if after["hook_notes"]:
        print("\n钩子仍有问题：")
        for note in after["hook_notes"]:
            print("  ! %s" % note)


def analyze(path):
    """读取并评分，返回 (result, error)。"""
    try:
        text = read_text(path)
    except OSError:
        return None, "读不到文件：%s" % path
    body_lines = extract_body(text)
    if not body_lines:
        return None, "没有解析到正文：%s" % path
    return score(text, body_lines), None


def main():
    parser = argparse.ArgumentParser(description="短视频口播 / 旁白 / 小红书笔记文案自查")
    parser.add_argument("path", help="文案文件路径，或 - 表示从 stdin 读取")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--min-score", type=int, default=85, help="交付线，默认 85")
    parser.add_argument("--compare", metavar="OLD", help="改稿前的版本路径，与 path 对比出分数变化")
    parser.add_argument("--platform", default="douyin",
                        help="douyin（默认）/ shipinhao / xiaohongshu，影响标签数量和违禁词平台规则")
    parser.add_argument("--voiceover", action="store_true", help="旁白稿：按 4 字/秒估算时长")
    parser.add_argument("--non-commercial", action="store_true",
                        help="确认无任何商业属性（不带货、不卖课、不接广、不引流）时使用；拿不准就别加")
    parser.add_argument("--industry", default="", help="叠加行业规则，如 medical,cosmetics,food,finance,education")
    parser.add_argument("--no-precheck", action="store_true", help="只用内置词表，不调用违禁词检查词表")
    args = parser.parse_args()

    global WORDS_PER_SECOND
    if args.voiceover:
        WORDS_PER_SECOND = 4.0
    plat = PLATFORM_ALIASES.get(args.platform, args.platform)
    if plat not in PLATFORM_TAGS:
        print("未知平台：%s（可用 douyin / shipinhao / xiaohongshu）" % args.platform, file=sys.stderr)
        return 2
    OPTIONS["platforms"] = (plat,)
    OPTIONS["commercial"] = not args.non_commercial
    OPTIONS["industries"] = tuple(x.strip() for x in args.industry.split(",") if x.strip())
    OPTIONS["use_precheck"] = not args.no_precheck

    after, err = analyze(args.path)
    if err:
        print(err, file=sys.stderr)
        return 2

    if args.compare:
        before, err = analyze(args.compare)
        if err:
            print(err, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps({"before": before, "after": after}, ensure_ascii=False, indent=2))
        else:
            print_compare(before, after, args.min_score)
        return 0 if after["total"] >= args.min_score else 1

    if args.json:
        print(json.dumps(after, ensure_ascii=False, indent=2))
    else:
        print_report(after, args.min_score)
    return 0 if after["total"] >= args.min_score else 1


if __name__ == "__main__":
    sys.exit(main())
