#!/usr/bin/env python3
"""从 previews/baseline.png 与 previews/candidate.png 裁出同位置局部，按原像素 ×2 最近邻并排。
运行：python source/compare_crops.py → previews/compare-crops_cpu-preview.png（随后需盖“CPU 预览 · 非游戏实拍”标记）"""
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
B, C = (Image.open(ROOT / "previews" / f"{n}.png").convert("RGB") for n in ("baseline", "candidate"))
BOX = [("KitShell lid", (250, 150, 400, 240)), ("KitRubber corner", (270, 280, 330, 420)),
       ("KitMetal handle (stopped: baseline)", (130, 275, 250, 350)), ("CabinetCoat lip (stopped: baseline)", (680, 410, 900, 470))]
tiles = []
for name, bx in BOX:
    pair = [im.crop(bx).resize(((bx[2] - bx[0]) * 2, (bx[3] - bx[1]) * 2), Image.NEAREST) for im in (B, C)]
    tiles.append((name, pair))
W = 20 + max(p[0].width * 2 + 20 for _, p in tiles)
H = 40 + sum(p[0].height + 34 for _, p in tiles)
out = Image.new("RGB", (W, H), (20, 24, 28)); d = ImageDraw.Draw(out)
d.text((10, 10), "Same light / same camera, native pixels x2.  left = baseline constants   right = candidate", fill="white")
y = 36
for name, (b, c) in tiles:
    d.text((10, y), name, fill=(190, 198, 204)); out.paste(b, (10, y + 16)); out.paste(c, (20 + b.width, y + 16)); y += b.height + 34
out.save(ROOT / "previews" / "compare-crops_cpu-preview.png"); print("previews/compare-crops_cpu-preview.png")
