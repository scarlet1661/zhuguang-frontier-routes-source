"""Compose the R26 -> R27 offline comparison (same cameras) without Blender."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01HelmOffline/R27"
R26 = OUT.parent / "R26/renders"
LABELS = {"sill-port": "左舷台（正座左看）", "sill-starboard": "右舷台（正座右看）",
          "panel-port": "左舷台开关板近景", "bin-starboard": "右舷台储物斗近景",
          "door-side": "门侧后隔壁", "rear": "回头看舱门", "whole": "进舱整舱"}
NAMES = ["sill-port", "sill-starboard", "panel-port", "bin-starboard", "door-side", "rear"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(names, target):
    new = OUT / "renders"
    a = json.loads((R26 / "frames.json").read_bytes())
    b = json.loads((new / "frames.json").read_bytes())
    if a["sourceSHA256"] != sha(R26.parent / "K01-R26.blend") or b["sourceSHA256"] != sha(OUT / "K01-R27.blend"):
        raise SystemExit("Frames belong to another scene")
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, len(names) * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, name in enumerate(names):
        x26, x27 = a["frames"][name], b["frames"][name]
        if any(x26[k] != x27[k] for k in ("eye", "aim", "fov")):
            raise SystemExit("Different cameras: " + name)
        for j, (folder, tag, frame) in enumerate(((R26, "R26 改前", x26), (new, "R27 改后", x27))):
            src = folder / (name + ".png")
            if sha(src) != frame["sha256"]:
                raise SystemExit("Frame identity changed: " + str(src))
            x, y = j * w, i * (h + caption)
            with Image.open(src) as img:
                canvas.paste(img.convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y + caption))
            draw.text((x + 12, y + 5), f"{tag}　{LABELS.get(name, name)}　·　离线渲染", font=font,
                      fill=(224, 230, 225))
    canvas.save(OUT / target, quality=93, subsampling=0)
    print(OUT / target)


if __name__ == "__main__":
    compare(NAMES, "r26-r27-equipment.jpg")
