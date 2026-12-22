"""Local-only review of a benchmark, a topic card and the actual draft. Never calls a model."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from check_topic_plan import array, obj, review, text, thin, words

SCORES = ("用户相关度", "停留潜力", "信任价值", "成交价值", "本地属性", "执行难度", "时效性")
ROUND_KEYS = (("problem", "mechanism", "alternative"),
              ("opening", "turn", "evidence", "ending"),
              ("blindQuestion", "brandProof", "rights", "delivery"))
REQUIRED = {"speech": "VT", "silent": "V", "image": "I", "text": "T"}
BANDS = {"video": "V", "image": "I", "text": "T"}
REJECT = re.compile(r"^(?:通过|已通过|没问题|一样|相同|已完成|合格|已核|已检查|是|遵循原作|原创|不适用|无|略|正常|一致|示例|OK|pass)$", re.I)


def meaningful(value):
    return not thin(value) and not REJECT.fullmatch(words(value))


def hash_of(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def group(row, keys):
    return [text(row.get(k)) for k in keys]


TARGETS = {"douyin", "xiaohongshu", "wechat", "geo"}


def channels(item):
    return [text(obj(v).get("platform")) for v in array(item.get("platformVersions"))]


def round_keys(packet, step):
    targets = channels(obj(packet.get("item")))
    if packet.get("stage") in ("draft","finished"):
        targets = [obj(packet.get("topicRef")).get("platform")]
    if step == 2 and "douyin" not in targets:
        return ("opening", "evidence")
    return ROUND_KEYS[step-1]


def card_key(item):
    """Stable across MCP input and readback. The server independently checks these fields."""
    parts = []
    for p in array(item.get("segments")):
        p = obj(p)
        ref = obj(p.get("benchmarkRef"))
        parts.append(group(p, ("role", "says", "visual", "solutionPoint")) +
                     [text(ref.get("recordId")), str(ref.get("segment") or ""), text(ref.get("anchor"))])
        if parts[-1][0] == "演示/证据":
            parts[-1][0] = "演示证据"
        parts[-1].extend([str(int(ref["atSec"] * 1000)) if type(ref.get("atSec")) in (float,int) else "",
                          text(p.get("evidenceRef")), text(p.get("productId"))])
    primary = next((text(obj(t).get("text")) for t in array(item.get("titles")) if obj(t).get("isPrimary")), "")
    cover = text(obj(item.get("coverTitle")).get("text"))
    versions = [[text(v.get("platform")), text(v.get("title")) or primary, text(v.get("coverTitle")) or cover,
                 text(v.get("diff"))] for v in map(obj, array(item.get("platformVersions")))]
    return hash_of([group(item, ("hook", "cta", "solutionAngle")), text(obj(item.get("coverTitle")).get("text")),
                    [text(obj(t).get("text")) for t in array(item.get("titles"))], parts, versions])


def located(prefix, e, src):
    if prefix == "V":
        a, b = e.get("startMs"), e.get("endMs")
        return (text(e.get("videoRef")) and type(a) is int and type(b) is int and 0 <= a < b
                and type(src.get("durationMs")) is int and b <= src["durationMs"]
                and array(e.get("modalitiesUsed")))
    if prefix == "I":
        return (text(e.get("imageRef")) and type(e.get("pageIndex")) is int and e["pageIndex"] >= 0
                and len(array(e.get("bbox"))) == 4)
    start, end = e.get("startChar"), e.get("endChar")
    return (text(e.get("snapshotRef")) and text(e.get("paragraphId"))
            and type(start) is int and type(end) is int and 0 <= start < end and text(e.get("quote")))


def profile_issues(src, label):
    errors, present = [], set()
    for profile in map(obj, array(src.get("profiles"))):
        prefix = BANDS.get(profile.get("form"))
        if not prefix or prefix in present:
            errors.append(label+"维度类型错误或重复")
            continue
        present.add(prefix)
        coverage = obj(profile.get("inputCoverage"))
        needed = {"T":["bodyComplete"], "V":["visualReadable", "alignmentKnown"],
                  "I":["originalImagesReadable","pageOrderKnown"]}[prefix]
        if prefix == "V" and src.get("kind") == "speech":
            needed += ["transcriptReadable"]
        if any(coverage.get(k) is not True for k in needed):
            errors.append(label+prefix+" 缺整篇、原图或已对齐的原片与文本")
        if prefix == "V" and src.get("kind") == "silent" and coverage.get("transcriptReadable") is True:
            errors.append(label+"有可用文本，不能按无台词处理")
        required = {f"{prefix}{i:02}" for i in range(1, 33)}
        reasons, seen, found = {}, set(), 0
        for row in map(obj, array(profile.get("annotations"))):
            key = text(row.get("dimensionId"))
            if key not in required or key in seen:
                errors.append(label+prefix+" 维度编号不在字典内或重复")
                continue
            seen.add(key)
            reason = words(row.get("reason"))
            if not meaningful(row.get("reason")):
                errors.append(label+key+" 缺本维度的解释")
            if row.get("status") == "observed":
                found += 1
                if reason in reasons:
                    errors.append(label+key+" 与 "+reasons[reason]+" 共用理由")
                reasons[reason] = key
                if not meaningful(row.get("observation")) or not any(
                        located(prefix, obj(e), src) for e in array(row.get("evidence"))):
                    errors.append(label+key+" 缺观察或定位证据")
            elif row.get("status") not in ("unknown", "not_applicable", "not_found"):
                errors.append(label+key+" 判断状态无效")
        if seen != required or not found:
            errors.append(label+prefix+" 32 维不齐或全部未知")
    kind = text(src.get("kind"))
    if kind not in REQUIRED:
        errors.append(label+"缺原作形式")
    for band in REQUIRED.get(kind, ""):
        if band not in present:
            errors.append(label+band+" 32 维未提交")
    return errors


def collect(packet):
    item = obj(packet.get("item"))
    refs = {text(obj(x).get("recordId")) for x in array(item.get("benchmarks"))}
    refs |= {text(x) for x in array(item.get("benchmarkRecordIds"))}
    main = text(packet.get("mainId"))
    sources = list(map(obj, array(packet.get("sources"))))
    return item, refs-{""}, main, sources


def inspect(packet, step):
    item, refs, main, sources = collect(packet)
    problems = []
    def need(ok, message):
        if not ok:
            problems.append(message)

    need(item.get("evidenceScore") in ("E2","E3"), "缺真实爆款证据等级，研究线索不能进入创作")
    targets = channels(item)
    imitate = "douyin" in targets
    need(bool(targets) and set(targets) <= TARGETS and len(targets) == len(set(targets)), "缺目标板块或版本重复，禁止按无对标原创处理")
    for v in map(obj, array(item.get("platformVersions"))):
        if v.get("platform") != "douyin":
            need(meaningful(v.get("diff")), "参考稿要写本平台具体应用，不能只给链接")
    adapted = [words(obj(v).get("diff")) for v in array(item.get("platformVersions")) if obj(v).get("platform") != "douyin"]
    need(len(set(adapted)) == len(adapted), "不同平台不能复用同一条应用说明")
    if packet.get("stage") in ("draft","finished"):
        ref = obj(packet.get("topicRef"))
        need(text(ref.get("id")) and type(ref.get("revision")) is int and ref["revision"] > 0
             and ref.get("platform") in targets and ref.get("id") == item.get("id")
             and ref.get("revision") == item.get("revision") and item.get("status") in ("APPROVED","SCHEDULED","PUBLISHED","REVIEWED"),
             "制作须回读本平台已定选题卡，绑定同一编号和修订")
        imitate = ref.get("platform") == "douyin"
    need(bool(item.get("hook")) and bool(item.get("titles")) and bool(obj(item.get("coverTitle")).get("text")), "缺卡片标题、封面标题或开头")
    need(bool(main) and main in refs, "主对标未锁定或不在选题卡中")
    need(len(sources) == len(refs) and {text(s.get("recordId")) for s in sources} == refs, "对标遗漏、重复或来源不符")
    need(packet.get("stage") in ("topic", "draft", "finished"), "未注明试写、成稿或成片阶段")
    parts = list(map(obj, array(item.get("segments"))))
    drafts = list(map(obj, array(packet.get("draft"))))
    lines_total, primary_parts = 0, []
    for pos, src in enumerate(sources, 1):
        label = f"对标 {pos} · "
        primary = src.get("recordId") == main
        problems.extend(profile_issues(src, label))
        need(bool(array(src.get("resultIds"))) and all(text(x) for x in src["resultIds"]), label+"缺拆解结果编号或本地核对记录编号")
        for key in ("question", "claim", "mechanism", "lossIfRemoved", "alternative", "metric", "boundary"):
            need(meaningful(src.get(key)), label+"缺 "+key)
        need(bool(re.search(r"[1-9]", words(src.get("metric")))), label+"爆款依据需有采集记录中的实际表现数值")
        lines = list(map(obj, array(src.get("lines"))))
        need(bool(lines) and type(src.get("sourceCount")) is int and len(lines) == src["sourceCount"], label+"原始条数与逐句/逐镜记录不符")
        prior, reasons = -1, set()
        for i, line in enumerate(lines, 1):
            need(type(line.get("n")) is int and line["n"] == i, label+f"第 {i} 行编号断开")
            need(all(meaningful(line.get(k)) for k in ("job", "why", "link")) and text(line.get("text")), label+f"第 {i} 行缺原句、功能、心理或上下文")
            at = line.get("at")
            valid = type(at) is int and at >= 0 and at >= prior
            need(valid, label+f"第 {i} 行时间或页序倒置")
            if valid:
                prior = at
            reason = words(line.get("why"))
            need(reason not in reasons, label+f"第 {i} 行逐句理由复用")
            reasons.add(reason)
        if src.get("kind") in ("speech", "silent"):
            need(type(src.get("durationMs")) is int and src["durationMs"] > prior and meaningful(src.get("tail")), label+"未核原片时长和尾部")
        if primary:
            lines_total = len(words("".join(text(x.get("text")) for x in lines)))
        if step < 2:
            continue
        cursor, previous, roles = 1, 0, set()
        units = list(map(obj, array(src.get("units"))))
        need(bool(units), label+"无逐段对照")
        need(len(units) <= 160, label+"单元过多，请按论证关系归组，保留逐句记录")
        covered, used = set(), {}
        if primary and units and imitate:
            need(units[0].get("role") == "opening" and units[-1].get("role") == "ending",
                 label+"主作首尾未对应原片")
        for i, unit in enumerate(units, 1):
            note = label+f"第 {i} 段 · "
            left, right, part = (unit.get(k) for k in ("first", "last", "part"))
            if type(left) is not int or type(right) is not int or not (1 <= left <= right <= len(lines)) or (imitate and left != cursor) or covered.intersection(range(left,right+1)):
                problems.append(note+"原作有断段、重叠或越界")
                continue
            covered.update(range(left,right+1))
            cursor = right + 1
            need(meaningful(unit.get("purpose")), note+"缺段落作用")
            need(unit.get("role") not in ("opening", "turn", "evidence", "ending") or
                 not primary or type(part) is int and part > 0, note+"主作关键功能未落稿")
            role = text(unit.get("role"))
            need(bool(role), note+"没有角色")
            if role in ROUND_KEYS[1]:
                roles.add(role)
            if part == 0 and type(part) is int:
                need(not primary and meaningful(unit.get("omit")), note+"只允许有理由地舍弃辅助段落")
                continue
            if type(part) is not int or not 1 <= part <= len(drafts):
                problems.append(note+"没有对应的自有稿段落")
                continue
            actual = text(drafts[part-1].get("text"))
            quote = text(unit.get("quote"))
            need(bool(quote) and quote in actual, note+"对应原句不在指定成稿段落")
            need(all(meaningful(unit.get(k)) for k in ("keep", "replace", "proof")), note+"缺保留逻辑、替换内容或自有依据")
            if primary and role in ("opening","evidence"):
                used[role] = (part, words(quote))
            if primary:
                need(not imitate or part >= previous, note+"主线顺序倒置")
                primary_parts.append(part)
            previous = part
        need(not imitate or cursor == len(lines)+1, label+"未覆盖原作结尾")
        need(previous > 0, label+"没有一处实际采用，移回观察素材")
        if primary and not imitate:
            need(len(used)==2 and len({v[0] for v in used.values()})==2 and len({v[1] for v in used.values() if v[1]})==2,
                 "参考稿须在不同段落举证读者切入与论据应用，两处都要能定位到实稿")
        if primary and imitate:
            need(set(ROUND_KEYS[1]) <= roles, "主对标缺开头、转折、证据或结尾对应")
            need(len(set(primary_parts)) >= min(len(parts), 3) and bool(primary_parts)
                 and primary_parts[0] == 1 and primary_parts[-1] == len(drafts), "主线未贯穿自己的开头、推进和结尾")
    if step >= 2:
        basic = review(item)
        problems.extend(basic["需修改"] + basic["需核实"])
        need(bool(drafts) and len(drafts) == len(parts), "缺完整自有稿，或与选题卡分段不一致")
        for i, (part, draft) in enumerate(zip(parts, drafts), 1):
            need(meaningful(draft.get("text")) and meaningful(draft.get("visual")), f"第 {i} 段无可用稿句或可见动作")
            if packet.get("stage") == "topic":
                need(text(draft.get("text")) == text(part.get("says")) and text(draft.get("visual")) == text(part.get("visual")),
                     f"第 {i} 段试写与选题卡不一致")
            need(not imitate or i in primary_parts or meaningful(draft.get("addition")), f"第 {i} 段自有补充缺理由")
        contract = obj(packet.get("contract"))
        for k in (("question", "claim", "turn", "ending", "difference") if imitate else ("question", "claim", "difference")):
            need(meaningful(contract.get(k)), "缺本稿命题对照 "+k)
        if packet.get("stage") != "topic":
            need(meaningful(packet.get("readback")), "未核最终版本")
        if packet.get("stage") == "finished":
            need(meaningful(packet.get("playback")), "未核实际成片或成品")
    if step >= 3:
        scores = obj(packet.get("scores"))
        for key in SCORES:
            entry = obj(scores.get(key))
            need(type(entry.get("value")) is int and 1 <= entry["value"] <= 5 and meaningful(entry.get("why")), key+"缺分数或依据")
        need(len({words(obj(scores.get(k)).get("why")) for k in SCORES}) == 7, "七维评分使用重复依据")
        draft = words("".join(text(x.get("text")) for x in drafts))
        for src in sources:
            raw = words("".join(text(obj(x).get("text")) for x in array(src.get("lines"))))
            if raw and draft:
                need(not any(draft[j:j+10] in raw for j in range(len(draft)-9)), "有连续十字符重合，需改写后复核")
            if imitate and src.get("recordId") == main and src.get("kind") == "speech":
                need(lines_total and 4*lines_total <= len(draft)*5 <= 6*lines_total, "口播篇幅超出主对标的 80%–120%")
    return list(dict.fromkeys(problems))


def checklist(packet, step, record):
    _, _, main, sources = collect(packet)
    src = next((s for s in sources if s.get("recordId") == main), {})
    errors = []
    checks = obj(record.get("checks"))
    if type(record.get("round")) is not int or record.get("round") != step or record.get("digest") != hash_of(packet) or record.get("decision") != "pass":
        errors.append("轮次、版本或结论不符")
    for key in round_keys(packet, step):
        entry = obj(checks.get(key))
        quote = text(entry.get("quote"))
        pool = src.get("lines") if step == 1 else packet.get("draft")
        if not quote or not any(quote in text(obj(x).get("text")) for x in array(pool)):
            errors.append(key+" 无法在本轮对应原文中定位")
        if step == 2 and not any(obj(u).get("role") == key and text(obj(u).get("quote")) == quote for u in array(src.get("units"))):
            errors.append(key+" 未指向主作对应单元")
        if not meaningful(entry.get("why")) or words(entry.get("why")) == words(quote):
            errors.append(key+" 缺独立复核理由")
    return errors


def assess(packet, records, step):
    errors = inspect(packet, step)
    reasons = set()
    for n in range(1,step+1):
        record = obj(records.get(n))
        errors.extend(f"复核 {n} · "+w for w in checklist(packet, n, record))
        for key in round_keys(packet, n):
            why = words(obj(obj(record.get("checks")).get(key)).get("why"))
            if why and why in reasons:
                errors.append(f"复核 {n} · 重复使用检查说明")
            reasons.add(why)
    return list(dict.fromkeys(errors))


def summary(packet, records):
    item, refs, main, sources = collect(packet)
    src = next(s for s in sources if s.get("recordId") == main)
    return {
        "performance": src["metric"],
        "mainId": main, "cardKey": card_key(item), "digest": hash_of(packet),
        "sources": [{"recordId": s["recordId"], "kind": s["kind"],
                     "resultIds": array(s.get("resultIds")), "count": s["sourceCount"]} for s in sources],
        "question": src["question"], "claim": src["claim"], "mechanism": src["mechanism"],
        "transfer": packet["contract"]["difference"],
        "moves": [{k: u[k] for k in ("first","last","part","role","quote","keep","replace","proof")} for u in src["units"]],
        "scores": [packet["scores"][key]["value"] for key in SCORES],
        "rounds": [{"round":n, "checks":[{"key":k, "why":records[n]["checks"][k]["why"]} for k in keys]}
                   for n, keys in ((n,round_keys(packet,n)) for n in (1,2,3))]
    }


def main():
    cli = argparse.ArgumentParser(description="在每次内容复核后，核对当轮证据及之前的回执")
    cli.add_argument("file", type=Path)
    cli.add_argument("--round", type=int, choices=[1,2,3])
    args = cli.parse_args()
    file = args.file
    read = lambda p: json.loads(p.read_text(encoding="utf-8-sig"))
    try:
        packet = read(file)
        if not isinstance(packet, dict):
            raise ValueError()
        digest = hash_of(packet)
        if not args.round:
            print(json.dumps({"digest":digest,"初筛退回":inspect(packet,3),"可交付":False},ensure_ascii=False))
            return 3
        step = args.round
        # A failed or interrupted re-review must not leave a usable pass for a later round.
        for n in range(step, 4):
            path = file.with_suffix(f".pass{n}.json")
            if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
                raise ValueError()
            if path.exists():
                existing = read(path)
                if obj(existing).get("round") != n or not obj(existing).get("receipt"):
                    raise ValueError()
                path.write_text(json.dumps({"round":n,"receipt":"invalid","complete":False}), encoding="utf-8")
        records, prior = {}, ""
        for n in range(1, step+1):
            records[n] = read(file.with_suffix(f".review{n}.json"))
            if n < step:
                receipt = read(file.with_suffix(f".pass{n}.json"))
                expected = hash_of([digest,n,records[n],prior])
                if obj(receipt).get("receipt") != expected or obj(receipt).get("digest") != digest:
                    print("退回：前轮回执已失效，重新从第一轮核对")
                    return 1
                prior = expected
        errors = assess(packet, records, step)
        if errors:
            print(json.dumps({"退回":errors,"可交付":False},ensure_ascii=False))
            return 1
        passed = {"round":step, "digest":digest, "receipt":hash_of([digest,step,records[step],prior]),
                  "cardKey":card_key(packet["item"]),"complete":step==3}
        if step == 3 and packet["stage"] == "topic":
            passed["benchmarkReview"] = summary(packet, records)
        file.with_suffix(f".pass{step}.json").write_text(json.dumps(passed,ensure_ascii=False,indent=2),encoding="utf-8")
        print(f"第 {step} 轮证据核对通过。"+("已核三轮记录，仍以实际审读为准。" if step==3 else "尚不可交付。"))
        return 0
    except (OSError,ValueError,TypeError,KeyError,RecursionError,AttributeError,OverflowError):
        print("退回：缺少本轮材料、前轮回执或格式错误，未核定通过")
        return 2


if __name__ == "__main__":
    sys.exit(main())
