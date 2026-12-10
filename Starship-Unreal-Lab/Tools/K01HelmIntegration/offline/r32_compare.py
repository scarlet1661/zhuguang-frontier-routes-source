"""R31 -> R32 ordinary-client sheets (no Blender, no engine). Every frame is checked against its receipt.

    r32_compare.py    writes native-r32/r31-r32-shipping-rework.jpg (the six R31 detail cameras, both rounds)
                      native-r32/r29b-r32-shipping-pairs.jpg (the R29b cameras, base and result)
                      and native-r32/r32-shipping-new-views.jpg when the author added cameras
"""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[3]
EVIDENCE = LAB / "Automation/Evidence/K01HelmIntegration"
BASE, OLD, NEW = EVIDENCE / "native-r29b", EVIDENCE / "native-r31", EVIDENCE / "native-r32"
REWORK = {"compass": "左窗柱罗盘与自差卡", "lamp": "右窗柱地图灯", "strip-low": "压条近景", "deck-aft": "后甲板压条",
          "visor-edge": "遮阳板包边", "under-shelf": "托台下方立面", "sill-port": "左舷台下立面",
          "sill-starboard": "右舷台下立面", "feet": "脚舱后壁", "pilot": "正座眼位", "whole": "进舱整舱"}
PAIRS = {"pilot-workspace-clean": "驾驶座", "whole": "进舱整舱", "sill-port": "左舷台与左侧窗",
         "sill-starboard": "右舷台与右侧窗", "under-shelf": "托台下方（R29b 修订件）", "rear": "回头看舱门"}
W, H, CAPTION = 960, 540, 38


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(native):
    return json.loads((native / "isolated-shipping.json").read_bytes())


def frame(native, name):
    data = receipt(native)
    src = native / data["cameraFolder"] / "haven/1080" / (name + ".png")
    if not data["passed"] or sha(src) != data["captures"]["1080"]["images"][name + ".png"]:
        raise SystemExit("Client frame differs from its receipt: " + str(src))
    return src


def has(native, name):
    return name + ".png" in receipt(native)["captures"]["1080"]["images"]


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


def main():
    cells = []
    for name, label in REWORK.items():
        cells.append((frame(OLD, name), f"R31　{label}　·　普通客户端实拍 1080p"))
        cells.append((frame(NEW, name), f"R32　{label}　·　普通客户端实拍 1080p"))
    sheet(cells, 2, NEW / "r31-r32-shipping-rework.jpg")
    cells = []
    for name, label in PAIRS.items():
        if has(BASE, name) and has(NEW, name):
            cells.append((frame(BASE, name), f"R29b　{label}　·　普通客户端实拍 1080p"))
            cells.append((frame(NEW, name), f"R32　{label}　·　普通客户端实拍 1080p"))
    sheet(cells, 2, NEW / "r29b-r32-shipping-pairs.jpg")
    known = set(receipt(OLD)["captures"]["1080"]["images"]) | set(receipt(BASE)["captures"]["1080"]["images"])
    fresh = sorted(set(receipt(NEW)["captures"]["1080"]["images"]) - known)
    if fresh:
        sheet([(frame(NEW, n[:-4]), f"R32　{n[:-4]}　·　普通客户端实拍 1080p（新机位）") for n in fresh],
              2, NEW / "r32-shipping-new-views.jpg")


if __name__ == "__main__":
    main()
