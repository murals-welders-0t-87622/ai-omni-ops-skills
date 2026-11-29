# -*- coding: utf-8 -*-
"""
头像压缩脚本
将 avatars/ 下专家团头像统一压缩为 512x512、单张 ≤500KB 的 PNG，
符合 WorkBuddy 专家包头像规范。原图备份至 avatars/_originals/。
"""
import os
import shutil
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
AVATARS = os.path.join(BASE, "avatars")
BACKUP = os.path.join(AVATARS, "_originals")
TARGET_SIZE = (512, 512)
MAX_BYTES = 500 * 1024

# 需要处理的专家团头像（不动旧的 expert.png）
TARGETS = [
    "team.png",
    "geo-local-business-optimizer-team-lead.png",
    "geo-brand-data-expert.png",
    "geo-diagnosis-expert.png",
    "geo-keyword-expert.png",
    "geo-website-expert.png",
    "geo-knowledge-expert.png",
    "geo-proposal-expert.png",
    "geo-selfmedia-content-expert.png",
    "geo-thirdparty-content-expert.png",
    "geo-website-content-expert.png",
    "geo-publish-expert.png",
]


def compress_one(src_path, dst_path):
    img = Image.open(src_path)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
    else:
        img = img.convert("RGB")

    img = img.resize(TARGET_SIZE, Image.LANCZOS)

    has_alpha = img.mode == "RGBA"
    base = img if not has_alpha else img.convert("RGB")

    # 第一轮：直接 PNG 优化
    base.save(dst_path, "PNG", optimize=True)
    if os.path.getsize(dst_path) <= MAX_BYTES:
        return os.path.getsize(dst_path), "PNG 优化"

    # 第二轮起：逐步降低调色板颜色数
    for colors in (256, 192, 128, 96, 64):
        q = base.quantize(colors=colors, method=Image.MEDIANCUT)
        q.save(dst_path, "PNG", optimize=True)
        if os.path.getsize(dst_path) <= MAX_BYTES:
            return os.path.getsize(dst_path), f"PNG 量化 {colors} 色"

    # 兜底：转 JPEG 并降低质量（规范允许 JPG）
    for q in (88, 80, 72, 65):
        jpg_path = os.path.splitext(dst_path)[0] + ".jpg"
        base.save(jpg_path, "JPEG", quality=q, optimize=True)
        if os.path.getsize(jpg_path) <= MAX_BYTES:
            os.remove(dst_path)
            return os.path.getsize(jpg_path), f"JPEG q{q}（已改为 .jpg）"

    return os.path.getsize(dst_path), "仍超标，需人工处理"


def main():
    os.makedirs(BACKUP, exist_ok=True)
    print("=" * 68)
    print("头像压缩 · 目标 512x512 / 单张 ≤500KB")
    print("=" * 68)

    ok_count = 0
    for name in TARGETS:
        src = os.path.join(AVATARS, name)
        if not os.path.exists(src):
            print(f"  [缺失] {name}")
            continue
        bak = os.path.join(BACKUP, name)
        if not os.path.exists(bak):
            shutil.copy2(src, bak)

        before = os.path.getsize(src)
        after, method = compress_one(bak, src)
        w, h = Image.open(src).size
        flag = "OK " if after <= MAX_BYTES and (w, h) == TARGET_SIZE else "!! "
        if after <= MAX_BYTES and (w, h) == TARGET_SIZE:
            ok_count += 1
        print(f"  [{flag}] {name:44s} {w}x{h}  "
              f"{before/1024:7.0f}KB -> {after/1024:6.0f}KB  ({method})")

    print("-" * 68)
    print(f"完成：{ok_count}/{len(TARGETS)} 张符合规范（512x512，≤500KB）")
    print(f"原图备份：avatars/_originals/")
    print("=" * 68)


if __name__ == "__main__":
    main()
