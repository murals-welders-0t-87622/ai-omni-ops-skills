#!/usr/bin/env python3
"""封面缩略检查图生成器（本库自写）。

为一张封面生成人工检查用的图片：
  *_thumb200.png  缩到 200px 宽（最近邻）再放大回约 500px 宽，看缩略图里真正剩下什么
  *_gray.png      灰度图，代替眯眼测试，看主体与背景的明暗分离
  *_safe.png      叠加目标平台的遮挡区（半透明红）与安全区边框
  *_feed.png      与同行封面并排的信息流拼图（提供 --peers 时）

数值是经验参考值，最终以平台上传预览为准。脚本只准备图片，过不过关仍要实际看图判断。

用法：
  python cover_check.py 封面.png --platform douyin --out 输出目录
  python cover_check.py 封面.png --platform xiaohongshu --out 输出目录 --peers a.png b.png c.png
"""
import argparse
import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    sys.exit("需要 Pillow：python -m pip install Pillow")

# 遮挡区按画面比例给出：(左, 上, 右, 下) 均为 0–1 的比例；推荐画幅为 (宽, 高)。
PLATFORMS = {
    "douyin": {"name": "抖音", "size": (1080, 1920),
               "blocked": [(0.80, 0.0, 1.0, 1.0), (0.0, 0.76, 1.0, 1.0)]},
    "kuaishou": {"name": "快手", "size": (1080, 1920),
                 "blocked": [(0.80, 0.0, 1.0, 1.0), (0.0, 0.78, 1.0, 1.0)]},
    "xiaohongshu": {"name": "小红书", "size": (1080, 1440),
                    "blocked": [(0.0, 0.87, 1.0, 1.0), (0.0, 0.0, 0.03, 1.0), (0.97, 0.0, 1.0, 1.0)]},
    "shipinhao": {"name": "视频号", "size": (1080, 1260),
                  "blocked": [(0.0, 0.0, 1.0, 0.05), (0.0, 0.95, 1.0, 1.0), (0.0, 0.0, 0.05, 1.0), (0.95, 0.0, 1.0, 1.0)]},
    "bilibili": {"name": "B站", "size": (1146, 717),
                 "blocked": [(0.0, 0.86, 1.0, 1.0), (0.80, 0.72, 1.0, 1.0)]},
    "xigua": {"name": "西瓜/头条", "size": (1920, 1080),
              "blocked": [(0.0, 0.80, 1.0, 1.0)]},
}
THUMB_W = 200
VIEW_W = 500
FEED_W = 375


def thumb_preview(img):
    w, h = img.size
    th = max(1, round(h * THUMB_W / w))
    small = img.resize((THUMB_W, th), Image.LANCZOS)
    vh = max(1, round(th * VIEW_W / THUMB_W))
    return small.resize((VIEW_W, vh), Image.NEAREST)


def safe_overlay(img, platform):
    base = img.convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = base.size
    for l, t, r, b in PLATFORMS[platform]["blocked"]:
        d.rectangle([l * w, t * h, r * w, b * h], fill=(255, 0, 0, 90))
    # 标出“标题建议放在上半部”的参考线（画面高度 50%）
    d.line([(0, h * 0.5), (w, h * 0.5)], fill=(255, 255, 0, 200), width=max(2, w // 300))
    return Image.alpha_composite(base, layer).convert("RGB")


def feed_mosaic(cover, peers, cols=3):
    tiles = [cover] + peers
    cell_w = FEED_W // cols
    ratio = cover.size[1] / cover.size[0]
    cell_h = round(cell_w * ratio)
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cell_w * cols, cell_h * rows), (245, 245, 245))
    # 把待测封面放在中间格（若格数允许），其余依次填充
    order = list(range(len(tiles)))
    center = min(len(tiles) - 1, (rows // 2) * cols + cols // 2)
    order[0], order[center] = order[center], order[0]
    for slot, idx in enumerate(order):
        t = tiles[idx].convert("RGB").resize((cell_w, cell_h), Image.LANCZOS)
        sheet.paste(t, ((slot % cols) * cell_w, (slot // cols) * cell_h))
    return sheet, center


def check(path, platform, out, peers=()):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    img = Image.open(path).convert("RGB")
    stem = Path(path).stem
    spec = PLATFORMS[platform]
    w, h = img.size
    rw, rh = spec["size"]
    ratio_ok = abs(w / h - rw / rh) < 0.01
    files = {}
    p = out / f"{stem}_thumb200.png"; thumb_preview(img).save(p); files["thumb200"] = str(p)
    p = out / f"{stem}_gray.png"; img.convert("L").save(p); files["gray"] = str(p)
    p = out / f"{stem}_safe.png"; safe_overlay(img, platform).save(p); files["safe"] = str(p)
    result = {"platform": spec["name"], "size": [w, h], "recommended": [rw, rh],
              "ratio_matches": ratio_ok, "exact_size": (w, h) == (rw, rh), "files": files,
              "notes": []}
    if not ratio_ok:
        result["notes"].append(f"画幅比例与{spec['name']}推荐的 {rw}×{rh} 不一致，会被加黑边或裁切")
    elif (w, h) != (rw, rh):
        result["notes"].append(f"比例正确但尺寸不是 {rw}×{rh}，导出时按推荐尺寸输出")
    if peers:
        sheet, slot = feed_mosaic(img, [Image.open(x) for x in peers])
        p = out / f"{stem}_feed.png"; sheet.save(p); files["feed"] = str(p)
        result["notes"].append(f"信息流拼图中待测封面位于第 {slot + 1} 格")
    result["notes"].append("请实际看图回答：主体认得出？一句话读得出？情绪看得出？关键元素避开红色区域？")
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="生成封面缩略检查图")
    ap.add_argument("image")
    ap.add_argument("--platform", choices=sorted(PLATFORMS), default="douyin")
    ap.add_argument("--out", default="cover_check_out")
    ap.add_argument("--peers", nargs="*", default=[])
    a = ap.parse_args(argv)
    for s in (sys.stdout,):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    print(json.dumps(check(a.image, a.platform, a.out, a.peers), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
