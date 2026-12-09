"""Render the R26 detail pass and pair it with the accepted R25 frames."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room
import r26_cabin as build

R25 = room.OUT.parent / "R25"
OUT = room.OUT.parent / "R26"
LABELS = {"whole": "整舱", "rear": "后隔框检修面", "wall": "右壁风口", "joint": "主屏提手",
          "overhead": "顶棚", "feet": "脚舱", "seat-deck": "座椅前缘", "stick": "操纵台"}


def compare(names, path):
    from PIL import Image, ImageDraw, ImageFont
    ident = room.preview.digest(build.CANDIDATE)
    new = OUT / ("renders-" + ident[:12])
    old = R25 / "renders-57741a30e5dc"
    a = room.read_json(old / "frames.json")
    b = room.read_json(new / "frames.json")
    if b["sourceSHA256"] != ident:
        raise ValueError("R26 frames belong to another scene")
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, len(names) * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, name in enumerate(names):
        x25, x26 = a["frames"][name], b["frames"][name]
        if any(x25[k] != x26[k] for k in ("eye", "aim", "fov")):
            raise ValueError("Different cameras: " + name)
        for j, (folder, tag, frame) in enumerate(((old, "R25 已验", x25), (new, "R26 细节补充", x26))):
            src = folder / (name + ".png")
            if room.preview.digest(src) != frame["sha256"]:
                raise ValueError("Frame identity changed: " + str(src))
            x, y = j * w, i * (h + caption)
            with Image.open(src) as img:
                if img.size != (1920, 1080):
                    raise ValueError("Expected the full 1080p frame")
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
        compare(args.names[1:], "r25-r26-detail.jpg")
        print("COMPARED", OUT / "r25-r26-detail.jpg")
    else:
        build.photograph(args.names)
