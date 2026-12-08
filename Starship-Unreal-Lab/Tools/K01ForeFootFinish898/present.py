"""Compare the two physical studies at the same scale and animate the A3 action."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


out = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01ForeFootFinish898"
old = out.parent / "K01ForeFootLock897"
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 23)


def pair(filename, left, right):
    width = 740
    with Image.open(left[0]) as source:
        height = round(width * source.height / source.width)
    board = Image.new("RGB", (width * 2 + 18, height + 54), "#1c2223")
    draw = ImageDraw.Draw(board)
    for i, (path, label) in enumerate((left, right)):
        x = 6 + i * (width + 6)
        draw.text((x + 6, 7), label, font=font, fill="#f0f0e8")
        with Image.open(path) as frame:
            board.paste(frame.convert("RGB").resize((width, height), Image.Resampling.LANCZOS), (x, 48))
    board.save(out / filename, quality=94)


pair("before-after.jpg", (old / "locked.png", "A2 · 原锁筒与固定耳"), (out / "locked.png", "A3 · 壳体、耳座与销头"))
pair("mounted-pair.jpg", (old / "mounted.png", "A2 · 登船侧装配"), (out / "mounted.png", "A3 · 同机位装配"))
pair("clay-pair.jpg", (out / "clay-quarter.png", "灰模 · 前斜侧"), (out / "clay-end.png", "灰模 · 反侧看筒端与连杆"))
pair("indicator.jpg", (out / "locked.png", "落地锁住"), (out / "released.png", "横销退回，脚垫仍在地面"))

frames = []
for i in range(41):
    with Image.open(out / f"cycle-{i:02}.png") as frame:
        frames.append(frame.convert("RGB"))
palette_source = Image.new("RGB", (360, 645))
for row, i in enumerate((0, 16, 40)):
    palette_source.paste(frames[i].resize((360, 215)), (0, 215 * row))
palette = palette_source.quantize(256)
indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
order = [*range(41), *range(39, 0, -1)]
indexed[0].save(out / "finish-cycle.gif", save_all=True, append_images=[indexed[i] for i in order[1:]],
                duration=[800 if i in (0, 40) else 300 if i == 11 else 60 for i in order],
                loop=0, optimize=False)
with Image.open(out / "finish-cycle.gif") as result:
    assert result.is_animated and result.n_frames >= 68
    print(f"{result.n_frames} encoded frames, {result.size}")
