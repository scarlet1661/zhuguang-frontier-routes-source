"""Draws renders/section/table-joint-section.png from section.npz (system Python with numpy and Pillow).

python under_section_draw.py <package dir>
"""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLOUR = {"pedestal": (203, 196, 172), "old hanger": (92, 104, 112), "old bosses": (176, 180, 184), "long bar": (58, 92, 128), "short bar": (72, 132, 150),
          "hanger": (96, 108, 116), "pins": (214, 170, 72), "other": (150, 150, 150)}
NAMES = {"pedestal": "桌柱 part_00181", "old hanger": "原吊座：方块、吊板、垫圈", "old bosses": "原销轴鼓和垫块", "long bar": "长连杆", "short bar": "短连杆",
         "hanger": "新折弯吊耳（两片）", "pins": "新轴销", "other": "其他"}
STATES = [("before", "改前（基线）"), ("after", "改后（本包）"), ("relief", "改后 + 可选桌柱让位")]
PLANE_NAMES = {"long pivot": "过长杆轴 Y 238.3", "short pivot": "过短杆轴 Y 229.2"}
SHARED = (226, 48, 48)


def main():
    package = Path(sys.argv[1]).resolve()
    root = package / "renders/section"
    meta = json.loads((root / "section.json").read_text(encoding="utf8"))
    arrays = np.load(root / "section.npz")
    cats = meta["categories"]
    font = lambda size: ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)
    sample = arrays["before|long pivot"]
    h, w = sample.shape
    pad, head, gap, legend = 24, 86, 18, 150
    sheet = Image.new("RGB", (pad * 2 + 3 * w + 2 * gap, pad + 2 * (head + h) + gap + legend), (247, 247, 244))
    draw = ImageDraw.Draw(sheet)
    table_row = int(round((meta["z"][1] - meta["tableUndersideZ"]) / meta["cmPerPixel"]))
    for r, (plane, plane_name) in enumerate(PLANE_NAMES.items()):
        for c, (state, state_name) in enumerate(STATES):
            image = arrays[f"{state}|{plane}"][::-1]                       # row 0 at the top
            rgb = np.full((h, w, 3), 255, dtype=np.uint8)
            count = np.zeros((h, w), dtype=np.uint8)
            for i, cat in enumerate(cats):
                mask = ((image >> i) & 1).astype(bool)
                rgb[mask] = COLOUR[cat]
                count += mask
            rgb[count > 1] = SHARED
            rgb[:max(table_row, 0)] = (228, 228, 224)                      # the table above its underside plane
            x, y = pad + c * (w + gap), pad + r * (head + h + gap) + head
            sheet.paste(Image.fromarray(rgb), (x, y))
            draw.rectangle((x, y, x + w - 1, y + h - 1), outline=(120, 120, 120))
            draw.line((x, y + table_row, x + w - 1, y + table_row), fill=(40, 40, 40), width=2)
            draw.text((x + 6, y + 4), "桌板", font=font(18), fill=(70, 70, 70))
            shared = meta["states"][f"{state} / {plane}"]["areaSharedByTwoCategoriesCm2"]
            draw.text((x, y - head + 6), state_name, font=font(26), fill=(20, 20, 20))
            draw.text((x, y - head + 44), f"{plane_name} · 红色＝两件占同一处 {shared:.2f} cm²", font=font(18), fill=(150, 30, 30) if shared else (40, 110, 60))
            bar = int(round(1.0 / meta["cmPerPixel"]))
            draw.line((x + w - bar - 12, y + h - 14, x + w - 12, y + h - 14), fill=(0, 0, 0), width=3)
            draw.text((x + w - bar - 12, y + h - 42), "1 cm", font=font(18), fill=(0, 0, 0))
    y = pad + 2 * (head + h) + gap + 16
    x = pad
    for cat in cats[:-1] + ["shared"]:
        colour = SHARED if cat == "shared" else COLOUR[cat]
        name = "两件占同一处（穿插或嵌入）" if cat == "shared" else NAMES[cat]
        draw.rectangle((x, y, x + 26, y + 26), fill=colour, outline=(90, 90, 90))
        draw.text((x + 34, y - 2), name, font=font(20), fill=(20, 20, 20))
        x += 60 + int(draw.textlength(name, font=font(20)))
        if x > sheet.width - 420:
            x, y = pad, y + 40
    draw.text((pad, sheet.height - 44), f"船头侧桌端接头的真实截面（横切面，左右为船体 X {meta['x'][0]}–{meta['x'][1]}，上下为 Z {meta['z'][0]}–{meta['z'][1]} cm）。作者离线计算，不是客户端画面。",
              font=font(18), fill=(70, 70, 70))
    sheet.save(root / "table-joint-section.png")
    print("SECTION SHEET", sheet.size)


if __name__ == "__main__":
    main()
