"""Marked before/after sheet from the author views: same crop of both frames side by side, changed places boxed and numbered.

python finish_compare.py <package dir>
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont

W = 760
ROWS = [
    ("aisle-galley", None, "走廊站位（约 1.7 m）", [((700, 320, 1010, 420), "1 水槽：盆壁不再有横穿的直纹，台面拉丝成束"), ((110, 0, 850, 105), "2 柜门：正常视距下仍是干净的涂层，看不出橘皮（应当如此）")]),
    ("door-graze-a", (250, 30, 690, 470), "柜门掠射（视线离门面 29°）灯位 A", [((275, 90, 560, 440), "3 细噪点换成 3–30 mm 的橘皮起伏；粗糙度均值 0.57 降到 0.50；差别细微")]),
    ("door-graze-b", (250, 30, 690, 470), "同机位，灯移到灯位 B", [((275, 90, 560, 440), "4 换灯位后同一处：改前改后差别很小，都没有亮点")]),
    ("basin-a", (200, 20, 1000, 560), "水槽（柜下灯位置）", [((310, 60, 400, 480), "5 盆壁：改前横向直纹穿过盆壁，改后纹路绕盆走，折弯处更顺"), ((203, 60, 305, 300), "6 台面：沿长向的拉丝束更清楚"), ((410, 380, 660, 520), "7 盆底：排水口周围保留原有使用痕迹")]),
    ("basin-b", (200, 20, 1000, 560), "同机位，灯转 90° 后移", [((700, 80, 940, 450), "8 灯转向后：右侧盆壁高光顺着盆壁走，改前是横向直纹")]),
    ("table-a", (0, 10, 700, 460), "餐桌坐姿（约 0.7 m）", [((95, 365, 360, 420), "9 杯底：露胎圈足，釉在足上方积厚"), ((60, 20, 350, 110), "10 口沿：釉薄处透出胎色"), ((420, 180, 700, 330), "11 碗内：等距同心环换成不规则拉坯痕")]),
    ("table-b", (0, 10, 700, 460), "同机位，灯后移降低", [((95, 60, 350, 400), "12 换灯位：口沿薄釉线和杯底露胎线仍在，杯壁环纹不再等距")]),
]


def main():
    package = Path(sys.argv[1]).resolve()
    src, out = package / "renders/author", package / "renders/compare"
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)
    strips = []
    for view, crop, title, marks in ROWS:
        pair = []
        for mode in ("before", "after"):
            img = Image.open(src / f"{view}-{mode}.png").convert("RGB")
            box = crop or (0, 0, *img.size)
            k = W / (box[2] - box[0])
            img = img.crop(box).resize((W, round((box[3] - box[1]) * k)), Image.LANCZOS)
            draw = ImageDraw.Draw(img)
            for (x0, y0, x1, y1), note in marks:
                r = [round((x0 - box[0]) * k), round((y0 - box[1]) * k), round((x1 - box[0]) * k) - 1, round((y1 - box[1]) * k) - 1]
                r = [max(2, r[0]), max(2, r[1]), min(W - 3, r[2]), min(img.height - 3, r[3])]
                draw.rectangle(r, outline=(255, 96, 32), width=3)
                num = note.split(" ")[0]
                draw.rectangle([r[0], r[1], r[0] + 16 + 12 * len(num), r[1] + 28], fill=(255, 96, 32))
                draw.text((r[0] + 7, r[1]), num, font=font, fill=(0, 0, 0))
            draw.rectangle([0, img.height - 30, 190, img.height], fill=(0, 0, 0))
            draw.text((8, img.height - 28), "改前（现装贴图）" if mode == "before" else "改后（本包贴图）", font=small, fill=(255, 255, 255))
            pair.append(img)
        h = pair[0].height
        notes = [m[1] for m in marks]
        strip = Image.new("RGB", (2 * W + 12, h + 34 + 26 * len(notes) + 10), (24, 24, 24))
        draw = ImageDraw.Draw(strip)
        draw.text((6, 4), title, font=font, fill=(255, 255, 255))
        strip.paste(pair[0], (0, 34))
        strip.paste(pair[1], (W + 12, 34))
        for i, note in enumerate(notes):
            draw.text((6, h + 38 + 26 * i), note, font=small, fill=(255, 200, 170))
        strips.append(strip)
    head = Image.new("RGB", (2 * W + 12, 64), (24, 24, 24))
    draw = ImageDraw.Draw(head)
    draw.text((6, 4), "H19 厨房三族材质：作者离线对照（Blender Cycles，同模型、同灯、同曝光，仅换三族贴图；其余表面统一灰）", font=small, fill=(255, 255, 255))
    draw.text((6, 32), "不是游戏画面。橙框在改前改后两图上位置相同，编号对应每行下方说明。", font=small, fill=(255, 200, 170))
    for part, rows in (("marked-1-coat", [0, 1, 2]), ("marked-2-basin", [3, 4]), ("marked-3-glaze", [5, 6])):
        parts = [head] + [strips[i] for i in rows]
        sheet = Image.new("RGB", (2 * W + 12, sum(p.height for p in parts)), (24, 24, 24))
        y = 0
        for p in parts:
            sheet.paste(p, (0, y))
            y += p.height
        sheet.save(out / f"{part}.jpg", quality=90)
        print("SHEET", part, sheet.size)
    (out / "marks.json").write_text(json.dumps([dict(view=v, crop=c, title=t, marks=[dict(box=list(b), note=n) for b, n in m]) for v, c, t, m in ROWS], ensure_ascii=False, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
