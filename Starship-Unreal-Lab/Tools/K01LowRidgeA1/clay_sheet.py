"""Place the same frame region side by side without altering aspect or lens."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01LowRidgeA1/clay"
VIEWS = [
    ("side", "通道侧斜 · 76°", (322, 326, 1662, 786)),
    ("stern", "尾斜 · 64°", (308, 348, 1316, 892)),
    ("top", "正交顶视 · 船首向右", (38, 70, 1162, 725)),
]


def main():
    revision = sys.argv[1].removeprefix("--") if len(sys.argv)>1 else ""
    chosen = "after-"+revision if revision else "after"
    before, after = [json.loads((OUT/name/"cameras.json").read_text()) for name in ("before",chosen)]
    assert before["cameras"] == after["cameras"]
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 24)
    width, gap, head = 804, 8, 40
    rows = []
    for name, caption, crop in VIEWS:
        height = round(width*(crop[3]-crop[1])/(crop[2]-crop[0]))
        row = Image.new("RGB",(width*2+gap,height+head),"#222a30")
        d = ImageDraw.Draw(row)
        for n, (kind, title) in enumerate((("before","原船壳"),(chosen, "A1 "+revision.upper() if revision else "A1 低折脊"))):
            x = n*(width+gap)
            with Image.open(OUT/kind/(name+".png")) as im:
                row.paste(im.convert("RGB").crop(crop).resize((width,height), Image.Resampling.LANCZOS), (x,head))
            d.text((x+10,3),title+"　"+caption, font=font,fill="#ebeff2")
        rows.append(row)
    board = Image.new("RGB",(rows[0].width,sum(row.height for row in rows)+gap*(len(rows)-1)),"#34404a")
    y = 0
    for row in rows:
        board.paste(row,(0,y))
        y += row.height+gap
    name = "A1-"+(revision+"-" if revision else "")+"clay-fixed-views.jpg"
    board.save(OUT/name,quality=94,subsampling=0)


if __name__ == "__main__":
    main()
