"""Render the R27 gasper pass and pair it with the accepted R26 frames."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room
import r27_cabin as build

R26 = room.OUT.parent / "R26"
OUT = room.OUT.parent / "R27"
LABELS = {"whole": "整舱", "rear": "后隔框", "wall": "右壁服务湾", "wall-bay": "风口近景",
          "joint": "主屏提手", "overhead": "顶棚", "feet": "脚舱", "seat-deck": "座椅前缘",
          "pilot": "驾驶位正向"}


def compare(names, path):
    from PIL import Image, ImageDraw, ImageFont
    ident = room.preview.digest(build.CANDIDATE)
    new = OUT / "renders"
    old = R26 / "renders"
    a = room.read_json(old / "frames.json")
    b = room.read_json(new / "frames.json")
    if a["sourceSHA256"] != "d450adcbdc8631769519fce58aa3bc38f4674014b48adeddb1c69c41a9fddad2":
        raise ValueError("R26 frames belong to another scene")
    if b["sourceSHA256"] != ident:
        raise ValueError("R27 frames belong to another scene")
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, len(names) * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, name in enumerate(names):
        x26, x27 = a["frames"][name], b["frames"][name]
        if any(x26[k] != x27[k] for k in ("eye", "aim", "fov")):
            raise ValueError("Different cameras: " + name)
        for j, (folder, tag, frame) in enumerate(((old, "R26 已过自检", x26), (new, "R27 风口机构", x27))):
            src = folder / (name + ".png")
            if room.preview.digest(src) != frame["sha256"]:
                raise ValueError("Frame identity changed: " + str(src))
            x, y = j * w, i * (h + caption)
            with Image.open(src) as img:
                canvas.paste(img.convert("RGB").resize((w, h), Image.Resampling.LANCZOS),
                             (x, y + caption))
            draw.text((x + 12, y + 5), f"{tag}　{LABELS.get(name, name)}　·　离线渲染",
                      font=font, fill=(224, 230, 225))
    canvas.save(OUT / path, quality=94, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.names[0] == "compare":
        compare(args.names[1:], "r26-r27-gaspers.jpg")
        print("COMPARED", OUT / "r26-r27-gaspers.jpg")
    else:
        build.photograph(args.names)
