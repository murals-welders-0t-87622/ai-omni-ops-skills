"""Read one candidate topic card. Report gaps without printing private content."""
import json
import math
import re
import sys
from pathlib import Path

LINK = re.compile(r"(?:https?://|www\.)[^\s，。；、）]+", re.I)
FILLER = re.compile(r"(?:待补充?|待拍摄?|待制作|未制作|尚未制作|资料已核实?|已核对?|待确认|见链接|参考原作|参考链接|参考资料|详见|来源|网址|同上|暂无|见上|详见附件|画面|证据|对标|链接|已验证|待提供|待定)")
ROLES = {"钩子", "痛点共鸣", "需求", "原因", "解决方案", "演示证据", "承接"}


def text(value):
    return value.strip() if isinstance(value, str) else ""


def obj(value):
    return value if isinstance(value, dict) else {}


def array(value):
    return value if isinstance(value, list) else []


def ids(value):
    return {text(i) for i in array(value) if text(i)}


def words(value):
    return "".join(re.findall(r"[\u3400-\u9fffA-Za-z0-9]", LINK.sub("", text(value)))).casefold()


def thin(value):
    # A short line can still be meaningful. Do not prescribe a word count.
    remainder = FILLER.sub("", words(value))
    return not remainder or remainder.isdigit()


def located(ref):
    seg, sec = ref.get("segment"), ref.get("atSec")
    return ((type(seg) is int and seg >= 1)
            or (type(sec) in (float, int) and 0 <= sec < math.inf)
            or not thin(ref.get("anchor")))


def review(card):
    errors, notes = [], []
    card = obj(card)
    parts = array(card.get("segments"))
    targets = ids(card.get("painIds"))
    products = ids(card.get("productIds"))
    refs = {text(obj(i).get("recordId")) for i in array(card.get("benchmarks"))} - {""}
    approved = ids(card.get("benchmarkRecordIds"))
    if approved and refs and not refs <= approved:
        errors.append("卡内对标与采集编号不一致")
    refs = refs or approved
    if not targets or thin(card.get("segment")) or thin(card.get("solutionAngle")):
        errors.append("补齐客户处境、痛点行和本品牌选角度的理由")
    if not refs:
        errors.append("缺少本卡对标采集记录")
    covered, seen, borrowed = set(), set(), False
    solutions, citations = {}, {}
    for number, item in enumerate(parts, 1):
        row = obj(item)
        prefix = f"第 {number} 段 · "
        role = text(row.get("role")).replace("演示/证据", "演示证据")
        if role not in ROLES or (number == 1 and role != "钩子"):
            errors.append(prefix + "核对段落角色及开头位置")
        seen.add(role)
        linked = ids(row.get("painIds"))
        covered |= linked
        if linked - targets or (role == "痛点共鸣" and not linked):
            errors.append(prefix + "痛点未指向本卡报告行")
        product = text(row.get("productId"))
        if (role == "解决方案" and not product) or (product and product not in products):
            errors.append(prefix + "方案要关联本卡已有产品")
        for field, label in (("says", "口播或内容"), ("visual", "可见的画面或图文呈现"),
                             ("solutionPoint", "具体困境与处理动作")):
            if thin(row.get(field)):
                errors.append(prefix + "缺少" + label)
        action = words(row.get("solutionPoint"))
        if action and action in solutions:
            errors.append(prefix + f"与第 {solutions[action]} 段方案相同，写出本段新增判断")
        solutions[action] = number
        evidence = row.get("evidenceRef")
        if isinstance(evidence, dict):
            gap = text(evidence.get("gap"))
            if "gap" in evidence:
                if thin(gap):
                    errors.append(prefix + "待补内容空泛")
                notes.append(prefix + "缺证据，核对负责人、取证动作、通过标准和失败改法。不可当成已证实")
            elif any(text(evidence.get(k)) for k in ("recordId", "workId", "ledgerId")) or text(obj(evidence.get("material")).get("recordId")):
                notes.append(prefix + "核对引用内容和位置，并在画面或方案中解释依据")
            else:
                errors.append(prefix + "证据引用没有可用定位")
        elif thin(evidence) or re.fullmatch(r"[a-zA-Z0-9_-]{16,}", text(evidence)):
            errors.append(prefix + "证据只有链接、占位或为空，补来源位置、所见事实和支持范围")
        else:
            key = words(evidence)
            if key in citations:
                notes.append(prefix + f"复用第 {citations[key]} 段依据，核对是否证明了不同的判断")
            citations[key] = number
        if row.get("benchmarkRef") is not None:
            ref = obj(row["benchmarkRef"])
            if text(ref.get("recordId")) not in refs or not located(ref):
                errors.append(prefix + "对标需指向本卡原作的有效段号、秒数或原句")
            else:
                borrowed = True
        elif "自有设计" not in text(evidence) + text(row.get("solutionPoint")) + text(row.get("visual")):
            notes.append(prefix + "标清原作位置或说明自有设计的理由")
    if not parts or not {"痛点共鸣", "解决方案", "演示证据"} <= seen:
        errors.append("保留首段钩子、痛点共鸣、解决方案和演示证据")
    if targets - covered:
        errors.append("有卡上痛点未落到任何段落")
    if not borrowed:
        errors.append("没有可定位的借鉴段落")
    return {"需修改": errors, "需核实": notes}


def main():
    if len(sys.argv) != 2:
        print("用法  python -B scripts/check_topic_plan.py 单卡.json")
        return 2
    try:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        print("无法读取单卡 JSON，请检查文件和编码")
        return 2
    result = review(obj(data).get("item", data))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("仅检查表格。即使无错也不能交付对标稿，须另跑 check_transfer.py 三轮并核对真实成稿。")
    return 1 if result["需修改"] else 3 if result["需核实"] else 0


if __name__ == "__main__":
    sys.exit(main())
