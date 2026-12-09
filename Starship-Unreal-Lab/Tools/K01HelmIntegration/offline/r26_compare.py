"""Compose the R25 -> R26 side-by-side detail comparison without Blender."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01HelmOffline/R26"
R25 = OUT.parent / "R25/renders-57741a30e5dc"
LABELS = {"whole": "整舱", "rear": "后隔框检修面", "wall": "右壁风口", "joint": "主屏提手",
          "overhead": "顶棚", "feet": "脚舱", "seat-deck": "座椅前缘", "stick": "操纵台"}
NAMES = ["whole", "rear", "wall", "joint", "feet", "seat-deck"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(names, target):
    ident = sha(OUT / "K01-R26.blend")
    new = OUT / "renders"
    a = json.loads((R25 / "frames.json").read_bytes())
    b = json.loads((new / "frames.json").read_bytes())
    if b["sourceSHA256"] != ident:
        raise SystemExit("R26 frames belong to another scene")
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, len(names) * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, name in enumerate(names):
        x25, x26 = a["frames"][name], b["frames"][name]
        if any(x25[k] != x26[k] for k in ("eye", "aim", "fov")):
            raise SystemExit("Different cameras: " + name)
        for j, (folder, tag, frame) in enumerate(((R25, "R25 已验", x25), (new, "R26 细节补充", x26))):
            src = folder / (name + ".png")
            if sha(src) != frame["sha256"]:
                raise SystemExit("Frame identity changed: " + str(src))
            x, y = j * w, i * (h + caption)
            with Image.open(src) as img:
                canvas.paste(img.convert("RGB").resize((w, h), Image.Resampling.LANCZOS),
                             (x, y + caption))
            draw.text((x + 12, y + 5), f"{tag}　{LABELS.get(name, name)}　·　离线渲染",
                      font=font, fill=(224, 230, 225))
    canvas.save(OUT / target, quality=94, subsampling=0)
    print(OUT / target)


if __name__ == "__main__":
    compare(NAMES, "r25-r26-detail.jpg")
