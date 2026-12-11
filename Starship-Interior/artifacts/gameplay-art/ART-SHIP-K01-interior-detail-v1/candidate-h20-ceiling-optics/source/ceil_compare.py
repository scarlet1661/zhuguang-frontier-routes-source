"""Before/after sheet with the changed places boxed and numbered.

python ceil_compare.py <package dir>          (system Python with Pillow)
Reads renders/clay/*-before.png and *-after.png; writes renders/compare/marked.jpg. Also drops frames.json rows whose image is gone.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/msyh.ttc"
RED = (230, 40, 40)
ROWS = [
    ("from-hold", "通道后端往前看（客户端同机位）", [((372, 0, 492, 102), "1"), ((770, 0, 852, 98), "1"), ((518, 148, 578, 204), "1"), ((716, 148, 762, 204), "1")]),
    ("from-helm-in", "通道前端往后看（客户端视线，眼位移进舱门内）", [((366, 56, 462, 148), "1"), ((648, 62, 708, 150), "1")]),
    ("trough-end", "灯槽端角近看", [((560, 130, 880, 420), "1")]),
    ("downlight", "下照灯近看", [((366, 96, 914, 596), "2")]),
    ("raceway-joint", "线槽接头近看", [((508, 208, 772, 482), "3")]),
    ("raceway-forward", "线槽前端近看", [((520, 222, 706, 476), "4")]),
    ("entry-light", "气闸入口灯仰视", [((0, 280, 1180, 430), "5")]),
]
NOTES = [
    "1  中部四条顶灯：发光面从贴着框口改成退进灯槽 2.2 厘米，外圈加薄唇，里面加斜面压条压住扩散板，四角斜接",
    "2  下照灯：一片平环换成灯筒，薄压圈，四级阶梯消眩圈，透镜退进 1.7 厘米",
    "3  线槽三处 1.2 厘米断口各加一个接头桥",
    "4  线槽前端离墙 1.8 厘米的悬空端加了靠墙端座，贴合檐口圆角",
    "5  气闸入口灯：原来灯盒裸露凸出 1.2 厘米，加了同截面灯槽",
]


def main():
    package = Path(sys.argv[1]).resolve()
    clay = package / "renders/clay"
    frames = json.loads((clay / "frames.json").read_text(encoding="utf8"))
    frames["frames"] = {k: v for k, v in frames["frames"].items() if (clay / k).exists()}
    for k, v in frames["frames"].items():
        assert hashlib.sha256((clay / k).read_bytes()).hexdigest() == v["sha256"], k
    (clay / "frames.json").write_text(json.dumps(frames, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    w, h, pad, head = 960, 540, 16, 44
    big, small = ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 22)
    sheet = Image.new("RGB", (2 * w + 3 * pad, len(ROWS) * (h + head) + pad + 36 * len(NOTES) + 20), "white")
    draw = ImageDraw.Draw(sheet)
    y = 0
    for view, title, boxes in ROWS:
        draw.text((pad, y + 6), title + "   左：改前   右：改后", fill="black", font=big)
        for col, mode in enumerate(("before", "after")):
            img = Image.open(clay / f"{view}-{mode}.png").convert("RGB").resize((w, h), Image.LANCZOS)
            x = pad + col * (w + pad)
            sheet.paste(img, (x, y + head))
            if mode == "after":
                for (x0, y0, x1, y1), tag in boxes:
                    k = w / 1280
                    box = [x + x0 * k, y + head + y0 * k, x + x1 * k, y + head + y1 * k]
                    draw.rectangle(box, outline=RED, width=3)
                    tx, ty = box[2] + 4, max(box[1], y + head + 2)
                    if tx + 30 > x + w:
                        tx = box[0] - 30
                    draw.rectangle([tx, ty, tx + 26, ty + 30], fill=RED)
                    draw.text((tx + 5, ty - 1), tag, fill="white", font=small)
        y += h + head
    y += pad
    for line in NOTES:
        draw.text((pad, y), line, fill="black", font=small)
        y += 36
    (package / "renders/compare").mkdir(parents=True, exist_ok=True)
    sheet.save(package / "renders/compare/marked.jpg", quality=88)
    print("COMPARE", sheet.size, len(frames["frames"]), "frames listed")


if __name__ == "__main__":
    main()
