"""Pair the existing B5 Shipping frames, preserving their scale and exposure."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


EVIDENCE = Path(__file__).resolve().parents[3] / "Automation" / "Evidence"
BEFORE = EVIDENCE / "TL26Batch04Scope" / "shipping" / "before" / "720"
AFTER = EVIDENCE / "TL26Batch05Entry" / "shipping" / "after" / "720"
OUTPUT = EVIDENCE / "TL26Batch05Entry" / "review"


def main():
    OUTPUT.mkdir(exist_ok=True)
    font = ImageFont.truetype("msyh.ttc", 22)
    for camera, name in (("r2-entry-locker", "航天服柜"), ("r2-entry-tools", "地质工具架")):
        canvas = Image.new("RGB", (2560, 760), (28, 30, 33))
        draw = ImageDraw.Draw(canvas)
        for index, (folder, label) in enumerate(((BEFORE, "改前"), (AFTER, "改后"))):
            with Image.open(folder / f"{camera}.png") as frame:
                if frame.size != (1280, 720):
                    raise ValueError(f"{camera} {label} resolution is {frame.size}")
                canvas.paste(frame.convert("RGB"), (1280 * index, 40))
            draw.text((1280 * index + 16, 4), f"听澜 · {name}　{label}　|　普通客户端 720p",
                      font=font, fill=(230, 231, 234))
        canvas.save(OUTPUT / f"{camera}-pair.png")


if __name__ == "__main__":
    main()
