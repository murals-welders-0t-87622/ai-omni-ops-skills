#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布前词面预检（本库自建）。

只做一件事：把稿子里值得人工复核的位置找出来。命中是“候选”，不是违规结论；
零命中也不等于安全。结论必须回到《违禁词检查》按语境、商业属性和主张对象判定。

用法：
    python precheck_scan.py --file 稿件.txt
    python precheck_scan.py --file 稿件.txt --non-commercial
    python precheck_scan.py --file 稿件.txt --industry medical,food --platform douyin,xiaohongshu
    python precheck_scan.py --file 稿件.txt --rules 品牌自定规则.md --json
    type 稿件.txt | python precheck_scan.py

退出码恒为 0（这是报告工具，不做放行判断）；参数或文件错误时为 2。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
DEFAULT_TERMS = HERE / "precheck_terms.json"
LEVEL_ORDER = {"必改候选": 0, "复核": 1, "提示": 2}
CONTEXT_RADIUS = 14
EXCLUDE_RADIUS = 8


# ------------------------------------------------------------------ 读取

def load_terms(path: str | Path | None = None) -> dict:
    """读取词条数据（默认同目录 precheck_terms.json）。"""
    p = Path(path) if path else DEFAULT_TERMS
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    if data.get("schemaVersion") != 1 or not isinstance(data.get("terms"), list):
        raise ValueError("不认识的词条数据格式：%s" % p)
    return data


def _split_list(value: str) -> list[str]:
    value = (value or "").strip()
    if not value or value in {"全部", "全平台", "all", "-"}:
        return []
    names = {"抖音": "douyin", "视频号": "shipinhao", "微信视频号": "shipinhao", "小红书": "xiaohongshu"}
    out = []
    for part in re.split(r"[,，、/\s]+", value):
        part = part.strip()
        if part:
            out.append(names.get(part, part))
    return out


def _table_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        s = line.strip()
        if not s.startswith("|"):
            continue
        # 表格里的“或”写作 \|，先保护再切列
        s = s.replace("\\|", "\u0000")
        cells = [c.strip().replace("\u0000", "|") for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:] if rows else []  # 去掉表头


def load_brand_rules(path: str | Path) -> dict:
    """读取品牌自定规则。

    支持两种格式：
    1. JSON：{"blacklist":[{"pattern","regex","reason","platforms","level","mode"}],
              "whitelist":[{"term","note"}], "semantic":[...], "notes":[...]}
    2. Markdown：按“## 黑名单”“## 白名单”“## 语义规则”“## 语义笔记”分区，前两区用表格：
       黑名单列：词或正则 | 为什么 | 平台 | 级别 | 判法
         - 以 re: 开头的是正则；表格里的“或”写作 \\|
         - 平台写“全部”或 抖音、视频号、小红书；级别写 必改/建议改/仅提示；判法写 语境判 或 见词即报
       白名单列：词 | 情境说明
    语义规则和语义笔记由智能体阅读套用，脚本只计数。
    """
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".json":
        data = json.loads(text)
        data.setdefault("blacklist", [])
        data.setdefault("whitelist", [])
        data.setdefault("semantic", [])
        data.setdefault("notes", [])
        return data
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        m = re.match(r"^#{2,3}\s*(.+?)\s*$", line)
        if m:
            current = m.group(1)
            sections[current] = []
            continue
        if current is not None:
            sections[current].append(line)

    def section(key: str) -> list[str]:
        for name, lines in sections.items():
            if key in name:
                return lines
        return []

    blacklist, warnings = [], []
    for cells in _table_rows(section("黑名单")):
        if not cells or not cells[0]:
            continue
        cells += [""] * (5 - len(cells))
        raw = cells[0]
        regex = raw.startswith("re:")
        if regex:
            try:
                re.compile(raw[3:])
            except re.error:
                warnings.append("黑名单正则无效，已跳过：%s" % raw)
                continue
        blacklist.append({"pattern": raw[3:] if regex else raw, "regex": regex, "reason": cells[1],
                          "platforms": _split_list(cells[2]), "level": cells[3] or "建议改",
                          "mode": "见词即报" if "见词" in cells[4] else "语境判"})
    whitelist = [{"term": c[0], "note": c[1] if len(c) > 1 else ""}
                 for c in _table_rows(section("白名单")) if c and c[0]]
    semantic = [c for c in _table_rows(section("语义规则")) if c and c[0]]
    notes = [ln.strip("-* ").strip() for ln in section("语义笔记") if ln.strip("-* ").strip()
             and not ln.strip().startswith("<!--")]
    return {"blacklist": blacklist, "whitelist": whitelist, "semantic": semantic, "notes": notes, "warnings": warnings}


def load_wordlist(path: str | Path) -> list[dict]:
    """读取品牌大词表（文件，或文件夹下的 .md/.txt），一行一词，可用 | 或 Tab 附原因；# 开头为说明行。

    词表条目按黑名单“语境判”参与扫描，结果进 brand_hits。
    """
    p = Path(path)
    if p.is_dir():
        files = sorted(x for x in p.iterdir() if x.suffix.lower() in {".md", ".txt"} and x.name.lower() != "readme.md")
    else:
        files = [p]
    out = []
    for f in files:
        for raw in f.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("<!--"):
                continue
            parts = re.split(r"\s*[|\t]\s*", line, maxsplit=1)
            word = parts[0].strip()
            reason = parts[1].strip() if len(parts) > 1 else ""
            if word:
                out.append({"pattern": word, "regex": False, "reason": reason or "品牌词表：%s" % f.name,
                            "platforms": [], "level": "建议改", "mode": "语境判"})
    return out


# ------------------------------------------------------------------ 匹配

def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _context(text: str, start: int, end: int, radius: int = CONTEXT_RADIUS) -> str:
    return text[max(0, start - radius): end + radius].replace("\n", " ")


def _finditer(text: str, pattern: str, regex: bool):
    if regex:
        try:
            yield from ((m.start(), m.end(), m.group(0)) for m in re.finditer(pattern, text))
        except re.error:
            return
    else:
        start = 0
        while pattern:
            i = text.find(pattern, start)
            if i < 0:
                break
            yield i, i + len(pattern), pattern
            start = i + len(pattern)


def _excluded(text: str, start: int, end: int, excludes: list[str]) -> bool:
    if not excludes:
        return False
    lo, hi = max(0, start - EXCLUDE_RADIUS), min(len(text), end + EXCLUDE_RADIUS)
    window = text[lo:hi]
    for pat in excludes:
        try:
            for m in re.finditer(pat, window):
                # 排除式必须覆盖到命中本身，避免远处无关词误伤
                if lo + m.start() < end and lo + m.end() > start:
                    return True
        except re.error:
            continue
    return False


def detect_industries(text: str, terms: dict | None = None) -> list[str]:
    """按内容实际讲了什么提示行业（不看自称）。出现两个及以上信号词才算。"""
    data = terms or load_terms()
    found = []
    for code, words in data.get("industrySignals", {}).items():
        if sum(1 for w in words if w in text) >= 2:
            found.append(code)
    return found


def _applies(term: dict, commercial: bool, industries: set[str], platforms: set[str]) -> bool:
    if term.get("scope") == "commercial" and not commercial:
        return False
    need = set(term.get("industries") or [])
    if need and not (need & industries):
        return False
    only = set(term.get("platforms") or [])
    if only and platforms and not (only & platforms):
        return False
    return True


def scan(text: str, *, commercial: bool = True, industries=(), platforms=(), brand_rules: dict | None = None,
         terms: dict | None = None, auto_industry: bool = True, radius: int = CONTEXT_RADIUS) -> dict:
    """词面预检。

    commercial   内容有商业属性（带货、卖课、广告、引流到私域、为付费服务铺垫）。不明时按 True。
    industries   行业代码，如 ("medical","finance")；auto_industry=True 时再按内容信号补充。
    platforms    目标平台代码 douyin / shipinhao / xiaohongshu；空表示按全部平台从严。
    brand_rules  load_brand_rules() 的结果。
    返回 {"hits", "myths", "brand_hits", "suppressed", "summary"}。
    """
    data = terms or load_terms()
    aliases = data.get("industryAliases", {})
    declared = set()
    for ind in industries or ():
        declared |= set(aliases.get(ind, [ind]))
    signals = detect_industries(text, data) if auto_industry else []
    active_industries = declared | set(signals)
    active_platforms = set(platforms or ())
    brand_rules = brand_rules or {"blacklist": [], "whitelist": []}

    white_spans = []
    for w in brand_rules.get("whitelist", []):
        for s, e, _ in _finditer(text, w.get("term", ""), False):
            white_spans.append((s, e, w.get("term", ""), w.get("note", "")))

    hits, suppressed, seen = [], [], set()
    for term in data["terms"]:
        if not _applies(term, commercial, active_industries, active_platforms):
            continue
        for s, e, matched in _finditer(text, term["pattern"], bool(term.get("regex"))):
            if _excluded(text, s, e, term.get("exclude") or []):
                continue
            key = (s, e, term["category"])
            if key in seen:
                continue
            seen.add(key)
            hit = {"id": term["id"], "term": matched, "start": s, "end": e, "line": _line_of(text, s),
                   "context": _context(text, s, e, radius), "category": term["category"], "rule": term["rule"],
                   "level": term["level"], "tip": term["tip"], "basis": term["basis"],
                   "source": "发布前审词条" if term.get("from") == "self-media-precheck" else "本库词条"}
            cover = next((w for w in white_spans if w[0] <= s and w[1] >= e), None)
            if cover:
                hit["whitelisted_by"] = cover[2]
                hit["whitelist_note"] = cover[3]
                suppressed.append(hit)
            else:
                hits.append(hit)

    brand_hits = []
    for i, rule in enumerate(brand_rules.get("blacklist", []), 1):
        only = set(rule.get("platforms") or [])
        if only and active_platforms and not (only & active_platforms):
            continue
        for s, e, matched in _finditer(text, rule.get("pattern", ""), bool(rule.get("regex"))):
            brand_hits.append({"id": "BR-BL-%02d" % i, "term": matched, "start": s, "end": e,
                               "line": _line_of(text, s), "context": _context(text, s, e, radius),
                               "category": "品牌自定", "rule": "BR-BL-%02d" % i, "level": rule.get("level", "建议改"),
                               "tip": rule.get("reason", ""), "basis": "品牌自定规则",
                               "mode": rule.get("mode", "语境判"), "source": "品牌规则"})

    myths = []
    for m in data.get("myths", []):
        for s, e, matched in _finditer(text, m["pattern"], bool(m.get("regex"))):
            myths.append({"term": matched, "line": _line_of(text, s), "context": _context(text, s, e, radius),
                          "myth": m.get("myth", ""), "tip": m["tip"]})

    hits.sort(key=lambda h: (LEVEL_ORDER.get(h["level"], 9), h["start"]))
    brand_hits.sort(key=lambda h: h["start"])
    by_level: dict[str, int] = {}
    by_category: dict[str, int] = {}
    for h in hits:
        by_level[h["level"]] = by_level.get(h["level"], 0) + 1
        by_category[h["category"]] = by_category.get(h["category"], 0) + 1
    summary = {
        "chars": len(text),
        "commercial": commercial,
        "declared_industries": sorted(declared),
        "industry_signals": signals,
        "industries_applied": sorted(active_industries),
        "platforms": sorted(active_platforms) or ["全部平台（从严）"],
        "hits": len(hits), "by_level": by_level, "by_category": by_category,
        "brand_hits": len(brand_hits), "suppressed_by_whitelist": len(suppressed), "myths": len(myths),
        "brand_semantic_rules": len(brand_rules.get("semantic", [])),
        "note": "命中只是复核候选，不是违规结论；零命中也要做全文语义检查。",
    }
    return {"hits": hits, "myths": myths, "brand_hits": brand_hits, "suppressed": suppressed, "summary": summary}


# ------------------------------------------------------------------ 输出

def render_text(result: dict) -> str:
    s = result["summary"]
    out = ["发布前词面预检（候选清单，不是结论）", "-" * 40,
           "字数 %d · 商业属性：%s · 平台：%s" % (s["chars"], "按有" if s["commercial"] else "无", "、".join(s["platforms"])),
           "行业：声明 %s；内容信号 %s" % ("、".join(s["declared_industries"]) or "无", "、".join(s["industry_signals"]) or "无"),
           "候选 %d 处（%s）· 品牌规则命中 %d · 白名单降噪 %d · 辟谣提示 %d" % (
               s["hits"], "，".join("%s %d" % kv for kv in s["by_level"].items()) or "无",
               s["brand_hits"], s["suppressed_by_whitelist"], s["myths"]), ""]
    for h in result["hits"]:
        out.append("[%s] 第%d行「%s」 %s %s｜…%s…" % (h["level"], h["line"], h["term"], h["rule"], h["category"], h["context"]))
        out.append("    改法：%s（依据：%s）" % (h["tip"], h["basis"]))
    if result["brand_hits"]:
        out.append("")
        out.append("品牌自定规则命中：")
        for h in result["brand_hits"]:
            out.append("[%s·%s] 第%d行「%s」 %s｜%s" % (h["level"], h["mode"], h["line"], h["term"], h["rule"], h["tip"]))
    if result["suppressed"]:
        out.append("")
        out.append("白名单降噪（仍请确认场景一致，白名单不豁免真实违规）：")
        for h in result["suppressed"]:
            out.append("  第%d行「%s」 %s，由白名单「%s」降噪" % (h["line"], h["term"], h["rule"], h["whitelisted_by"]))
    if result["myths"]:
        out.append("")
        out.append("辟谣提示（这些写法其实不用改成谐音）：")
        for m in result["myths"]:
            prefix = ("流传说法“%s”。" % m["myth"]) if m.get("myth") else ""
            out.append("  第%d行「%s」：%s%s" % (m["line"], m["term"], prefix, m["tip"]))
    for w in s.get("rule_warnings", []):
        out.append("规则文件提示：" + w)
    out.append("")
    out.append(s["note"])
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="发布前词面预检：找出值得复核的位置")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--file", help="UTF-8 文本文件；省略则从标准输入读")
    src.add_argument("--text", help="直接传入一段文本")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--commercial", dest="commercial", action="store_true", default=True, help="有商业属性（默认，从严）")
    g.add_argument("--non-commercial", dest="commercial", action="store_false", help="确认无任何转化承接")
    ap.add_argument("--industry", default="", help="逗号分隔：medical,cosmetics,food,finance,education,realestate,franchise,alcohol,tobacco")
    ap.add_argument("--no-auto-industry", action="store_true", help="不按内容信号补充行业")
    ap.add_argument("--platform", default="", help="逗号分隔：douyin,shipinhao,xiaohongshu；省略按全部平台从严")
    ap.add_argument("--rules", help="品牌自定规则文件（.md 或 .json）")
    ap.add_argument("--wordlist", action="append", default=[], help="品牌大词表文件或文件夹（一行一词，可附 |原因），可多次给")
    ap.add_argument("--context", type=int, default=CONTEXT_RADIUS, help="命中前后显示的字数")
    ap.add_argument("--terms", help="替换默认词条数据")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    a = ap.parse_args(argv)
    try:
        raw = a.text.encode("utf-8") if a.text is not None else (
            Path(a.file).read_bytes() if a.file else sys.stdin.buffer.read())
        for enc in ("utf-8-sig", "gbk"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            text = raw.decode("utf-8", errors="replace")
        terms = load_terms(a.terms)
        rules = load_brand_rules(a.rules) if a.rules else None
        if a.wordlist:
            rules = rules or {"blacklist": [], "whitelist": [], "semantic": [], "notes": [], "warnings": []}
            for w in a.wordlist:
                rules["blacklist"] = rules["blacklist"] + load_wordlist(w)
    except (OSError, ValueError) as exc:
        print("读取失败：%s" % exc, file=sys.stderr)
        return 2
    result = scan(text, commercial=a.commercial, industries=_split_list(a.industry), platforms=_split_list(a.platform),
                  brand_rules=rules, terms=terms, auto_industry=not a.no_auto_industry, radius=a.context)
    if rules and rules.get("warnings"):
        result["summary"]["rule_warnings"] = rules["warnings"]
    print(json.dumps(result, ensure_ascii=False, indent=1) if a.json else render_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
