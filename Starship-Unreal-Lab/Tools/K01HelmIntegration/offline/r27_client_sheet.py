"""Contact sheet of the R27 ordinary-client frames, each checked against the capture receipt."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01HelmIntegration/native-r27"
ROWS = [("sill-port", "左舷台 · 正座左看"), ("sill-starboard", "右舷台 · 正座右看"),
        ("panel-port", "左舷台开关板近景"), ("bin-starboard", "右舷台储物斗近景"),
        ("door-side", "门侧灭火瓶"), ("rear", "回头看舱门")]


def main():
    receipt = json.loads((OUT / "isolated-shipping.json").read_bytes())
    folder = OUT / receipt["cameraFolder"] / "haven/1080"
    images = receipt["captures"]["1080"]["images"]
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, 3 * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, (name, label) in enumerate(ROWS):
        src = folder / (name + ".png")
        if hashlib.sha256(src.read_bytes()).hexdigest() != images[name + ".png"]:
            raise SystemExit("Client frame differs from its receipt: " + name)
        x, y = (i % 2) * w, (i // 2) * (h + caption)
        with Image.open(src) as img:
            canvas.paste(img.convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y + caption))
        draw.text((x + 12, y + 5), f"R27　{label}　·　普通客户端实拍 1080p", font=font, fill=(224, 230, 225))
    canvas.save(OUT / "r27-shipping-equipment.jpg", quality=93, subsampling=0)
    print(OUT / "r27-shipping-equipment.jpg")


if __name__ == "__main__":
    main()
