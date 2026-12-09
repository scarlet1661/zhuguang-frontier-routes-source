"""R29 -> R30 ordinary-client sheets (no Blender, no engine). Every frame is checked against its receipt.

    r30_compare.py    writes native-r30/r29-r30-shipping-pairs.jpg (same cameras, both rounds, 1080p)
                      and native-r30/r30-shipping-new-views.jpg (cameras that exist only from R30 on)
"""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[3]
EVIDENCE = LAB / "Automation/Evidence/K01HelmIntegration"
OLD, NEW = EVIDENCE / "native-r29", EVIDENCE / "native-r30"
PAIRS = {"pilot-workspace-clean": "驾驶座", "windscreen": "风挡上框", "whole": "进舱整舱",
         "sill-port": "左舷台与左侧窗", "sill-starboard": "右舷台与右侧窗", "rear": "回头看舱门",
         "door-low": "门侧低位", "feet": "脚舱"}
FRESH = {"pilot": "正座眼位（作者机位）", "visor": "遮阳板", "compass": "左窗柱罗盘", "lamp": "右窗柱地图灯",
         "deck-aft": "后甲板", "cover": "甲板检修盖"}
W, H, CAPTION = 960, 540, 38


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frame(native, name):
    receipt = json.loads((native / "isolated-shipping.json").read_bytes())
    src = native / receipt["cameraFolder"] / "haven/1080" / (name + ".png")
    if not receipt["passed"] or sha(src) != receipt["captures"]["1080"]["images"][name + ".png"]:
        raise SystemExit("Client frame differs from its receipt: " + str(src))
    return src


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
    for name, label in PAIRS.items():
        cells.append((frame(OLD, name), f"R29　{label}　·　普通客户端实拍 1080p"))
        cells.append((frame(NEW, name), f"R30　{label}　·　普通客户端实拍 1080p"))
    sheet(cells, 2, NEW / "r29-r30-shipping-pairs.jpg")
    sheet([(frame(NEW, name), f"R30　{label}　·　普通客户端实拍 1080p（R29 无此机位）")
           for name, label in FRESH.items()], 2, NEW / "r30-shipping-new-views.jpg")


if __name__ == "__main__":
    main()
