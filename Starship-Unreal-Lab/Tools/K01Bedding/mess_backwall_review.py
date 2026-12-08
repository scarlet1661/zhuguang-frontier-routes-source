"""Pair the isolated client's aisle photographs and two actual-model grey studies."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

DINING = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
OUT = DINING / "mess-backwall-a2"


def pair(name, items, width):
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 25)
    tiles = []
    for label, path in items:
        with Image.open(path) as original:
            tile = original.convert("RGB").resize(
                (width, round(original.height * width / original.width)), Image.Resampling.LANCZOS)
        tiles.append((label, tile))
    gap, band = 8, 48
    board = Image.new("RGB", (2 * width + gap, band + max(tile.height for _, tile in tiles)), "#1f2529")
    draw = ImageDraw.Draw(board)
    for i, (label, tile) in enumerate(tiles):
        x = i * (width + gap)
        draw.text((x+12, 6), label, font=font, fill="#f1f0eb")
        board.paste(tile, (x, band))
    folder = OUT / "review"
    folder.mkdir(exist_ok=True)
    board.save(folder / name, quality=95, subsampling=0)


if __name__ == "__main__":
    pair("photo-clip-grey.jpg", [
        ("照片夹正面 · CPU 灰模", OUT / "grey/print-front.png"),
        ("斜侧 · 压片与相纸叠放", OUT / "grey/print-oblique.png")], 700)
    pair("aisle-comparison.jpg", [
        ("改前 · 通道原机位", DINING / "seat-b-fine/shipping/720/meal-closed.png"),
        ("A2 / B · 同机位实拍", OUT / "shipping/after/720/meal-closed.png")], 900)
