"""Offline R25 -> R29 comparison and the R29 ordinary-client contact sheet (no Blender needed).

    r29_compare.py offline   same cameras, accepted R25 against the revised R29b scene
    r29_compare.py client    R29b client frames, each checked against the capture receipt
"""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[3]
OUT = LAB / "Automation/Evidence/K01HelmOffline/R29b"
R25 = OUT.parent / "R25/renders-57741a30e5dc"
NATIVE = LAB / "Automation/Evidence/K01HelmIntegration/native-r29b"
LABELS = {"sill-port": "左舷台 · 正座左看", "sill-starboard": "右舷台 · 正座右看", "door-low": "门侧灭火瓶",
          "under-shelf": "右舷托台下方", "rear": "回头看舱门", "wall": "右壁", "panel-port": "左舷台开关板",
          "bin-starboard": "右舷台储物斗", "fastener": "检修面紧固件", "whole": "进舱整舱"}
W, H, CAPTION = 960, 540, 38


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sheet(cells, columns, target):
    rows = (len(cells) + columns - 1) // columns
    canvas = Image.new("RGB", (columns * W, rows * (H + CAPTION)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, (src, text) in enumerate(cells):
        x, y = (i % columns) * W, (i // columns) * (H + CAPTION)
        with Image.open(src) as img:
            canvas.paste(img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS), (x, y + CAPTION))
        draw.text((x + 12, y + 5), text, font=font, fill=(224, 230, 225))
    canvas.save(target, quality=93, subsampling=0)
    print(target)


def offline():
    a = json.loads((R25 / "frames.json").read_bytes())
    b = json.loads((OUT / "renders/frames.json").read_bytes())
    if a["sourceSHA256"] != sha(R25.parent / "K01-R25.blend") or b["sourceSHA256"] != sha(OUT / "K01-R29b.blend"):
        raise SystemExit("Frames belong to another scene")
    table = json.loads((OUT / "cameras.json").read_bytes())
    if table["sourceSHA256"] != b["sourceSHA256"]:
        raise SystemExit("Camera table belongs to another source")
    cells = []
    for name in ("sill-port", "sill-starboard", "door-low", "under-shelf", "rear", "wall"):
        x25, x29 = a["frames"][name], b["frames"][name]
        if any(list(x29[k]) != table["frames"][name][k] for k in ("eye", "aim")) or x29["fov"] != table["frames"][name]["fov"]:
            raise SystemExit("Offline frame and client camera table differ: " + name)
        if any(x25[k] != x29[k] for k in ("eye", "aim", "fov")):
            raise SystemExit("Different cameras: " + name)
        for folder, tag, frame in ((R25, "R25 已验", x25), (OUT / "renders", "R29b 修订", x29)):
            src = folder / (name + ".png")
            if sha(src) != frame["sha256"]:
                raise SystemExit("Frame identity changed: " + str(src))
            cells.append((src, f"{tag}　{LABELS[name]}　·　离线渲染"))
    sheet(cells, 2, OUT / "r25-r29b-equipment.jpg")


def client():
    receipt = json.loads((NATIVE / "isolated-shipping.json").read_bytes())
    if receipt["referenceSHA256"] != sha(OUT / "cameras.json"):
        raise SystemExit("Client frames were taken with another camera table")
    folder = NATIVE / receipt["cameraFolder"] / "haven/1080"
    cells = []
    for name in ("sill-port", "sill-starboard", "door-low", "under-shelf", "panel-port", "bin-starboard",
                 "rear", "fastener"):
        src = folder / (name + ".png")
        if sha(src) != receipt["captures"]["1080"]["images"][name + ".png"]:
            raise SystemExit("Client frame differs from its receipt: " + name)
        cells.append((src, f"R29b　{LABELS[name]}　·　普通客户端实拍 1080p"))
    sheet(cells, 2, NATIVE / "r29b-shipping-equipment.jpg")


if __name__ == "__main__":
    {"offline": offline, "client": client}[sys.argv[1]]()
