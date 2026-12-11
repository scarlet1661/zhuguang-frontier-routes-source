"""Draws renders/sections.json as renders/load-sections.png (system Python with Pillow, true scale, no Blender).

python seat_section_draw.py <package dir>
"""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

SCALE, PAD, Z0, Z1 = 30, 60, 43.5, 56.0
TITLE = {"X221.8": "纵剖 X=221.8（过左侧坐骨）", "X228.3": "纵剖 X=228.3（座面中线旁 0.3 厘米，两腿之间）",
         "Y165.5": "横剖 Y=165.5（过两侧坐骨）", "Y190.0": "横剖 Y=190.0（近前缘，过固定连杆）"}


def main():
    package = Path(sys.argv[1]).resolve()
    data = json.loads((package / "renders/sections.json").read_text(encoding="utf8"))
    font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 22)
    small = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 17)
    panels = []
    for row in data["planes"]:
        every = [p for group in (row["rest"], row["full"], row["old"]) for segs in group.values() for s in segs for p in s]
        lo, hi = min(p[0] for p in every) - 2.0, max(p[0] for p in every) + 2.0
        width, height = int((hi - lo) * SCALE) + 2 * PAD, int((Z1 - Z0) * SCALE) + 70
        image = Image.new("RGB", (width, height), (250, 250, 247))
        draw = ImageDraw.Draw(image)

        def at(p):
            return (PAD + (p[0] - lo) * SCALE, height - 20 - (p[1] - Z0) * SCALE)

        for z in range(44, 57):
            y = at((lo, z))[1]
            draw.line([(PAD, y), (width - PAD, y)], fill=(228, 228, 222), width=1)
            draw.text((6, y - 10), f"Z{z}", font=small, fill=(140, 140, 135))
        for segs in row["neighbours"].values():
            for s in segs:
                draw.line([at(s[0]), at(s[1])], fill=(60, 60, 60), width=2)
        for segs in row["old"].values():
            for s in segs:
                draw.line([at(s[0]), at(s[1])], fill=(70, 120, 220), width=1)
        for segs in row["rest"].values():
            for s in segs:
                draw.line([at(s[0]), at(s[1])], fill=(150, 150, 150), width=2)
        for segs in row["full"].values():
            for s in segs:
                draw.line([at(s[0]), at(s[1])], fill=(215, 60, 30), width=3)
        draw.text((PAD, 8), TITLE[row["name"]] + "　横轴 " + ("Y" if row["axis"] == 0 else "X") + f" {lo + 2:.0f} 到 {hi - 2:.0f} 厘米，1 格 = 1 厘米",
                  font=font, fill=(20, 20, 20))
        panels.append(image)
    legend = 44
    sheet = Image.new("RGB", (max(p.width for p in panels), sum(p.height for p in panels) + legend), (250, 250, 247))
    y = 0
    for panel in panels:
        sheet.paste(panel, (0, y))
        y += panel.height
    draw = ImageDraw.Draw(sheet)
    x = PAD
    for colour, text in (((215, 60, 30), "红：新坐垫和边条，满压"), ((150, 150, 150), "灰：新坐垫和边条，静态"),
                         ((70, 120, 220), "蓝：被替换的旧坐垫和旧包边"), ((60, 60, 60), "黑：未改动的邻件（座盘、滚边、座圈、连杆）")):
        draw.line([(x, y + 22), (x + 40, y + 22)], fill=colour, width=4)
        draw.text((x + 48, y + 9), text, font=small, fill=(20, 20, 20))
        x += 60 + int(small.getlength(text)) + 30
    sheet.save(package / "renders/load-sections.png")
    print("SECTIONS", sheet.size)


if __name__ == "__main__":
    main()
