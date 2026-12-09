"""Pair the accepted R24 offline frames with the R25 finish pass (no Blender needed)."""
import json
from hashlib import file_digest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01HelmOffline"
R24 = ROOT / "R24/renders-3db86baf8fee"


def current_r25():
    ident = digest(ROOT / "R25/K01-R25.blend")
    return ROOT / ("R25/renders-" + ident[:12])
LABELS = {"whole": "整舱", "rear": "后门", "wall": "右壁风口", "joint": "主屏提手",
          "overhead": "顶棚", "feet": "脚舱", "seat-deck": "座椅", "stick": "操纵杆",
          "brow": "遮光檐", "pilot": "驾驶位", "sill": "门槛踏磨条"}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main(names):
    R25 = current_r25()
    a, b = read(R24 / "frames.json"), read(R25 / "frames.json")
    if digest(ROOT / "R25/K01-R25.blend") != b["sourceSHA256"]:
        raise ValueError("R25 frames belong to another scene")
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, len(names) * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, name in enumerate(names):
        x24, x25 = a["frames"][name], b["frames"][name]
        if any(x24[k] != x25[k] for k in ("eye", "aim", "fov")):
            raise ValueError("Different cameras: " + name)
        for j, (folder, tag, frame) in enumerate(((R24, "R24 已验实拍前", x24),
                                                  (R25, "R25 材质归族后", x25))):
            src = folder / (name + ".png")
            if digest(src) != frame["sha256"]:
                raise ValueError("Frame identity changed: " + str(src))
            x, y = j * w, i * (h + caption)
            with Image.open(src) as img:
                if img.size != (1920, 1080):
                    raise ValueError("Expected the full 1080p frame")
                canvas.paste(img.convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y + caption))
            draw.text((x + 12, y + 5), f"{tag}　{LABELS.get(name, name)}　·　离线渲染",
                      font=font, fill=(224, 230, 225))
    out = ROOT / "R25/r24-r25-unified.jpg"
    canvas.save(out, quality=94, subsampling=0)
    print(out)


if __name__ == "__main__":
    main(("whole", "wall", "joint", "rear", "feet", "brow", "pilot"))
