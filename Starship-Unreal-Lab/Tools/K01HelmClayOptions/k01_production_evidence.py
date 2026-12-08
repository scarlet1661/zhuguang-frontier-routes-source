"""Pair native cockpit renders only if their projection and sampling match."""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def sheet(first, second, captions, file, tile_width=890):
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
    panels = [Image.open(path).convert("RGB") for path in (first, second)]
    if panels[0].size != panels[1].size:
        raise ValueError(f"Comparison image size mismatch at {file}")
    panels = [ImageOps.contain(p, (tile_width, 700), Image.Resampling.LANCZOS) for p in panels]
    width, height = panels[0].size
    out = Image.new("RGB", (2*width+22, height+52), "#172025")
    for x, panel, caption in zip((7, width+15), panels, captions):
        ImageDraw.Draw(out).text((x+5, 8), caption, font=font, fill="#e5ece8")
        out.paste(panel, (x,43))
    out.save(file, quality=95, subsampling=0)


if __name__ == "__main__":
    old, new = map(Path, sys.argv[1:3])
    captures = [load_json(folder/"cameras.json") for folder in (old/"final", new/"day")]
    verified = {}
    for shot, title in (("look-down", "驾驶位低头"), ("over-shoulder", "椅后全景"),
                        ("bridge-three-quarter", "主面板斜视"), ("bridge-hand", "驾驶员右手边")):
        left, right = (cap[shot] for cap in captures)
        for field in ("eye", "matrix", "horizontalFov", "width", "samples"):
            if left[field] != right[field]:
                raise ValueError(f"{shot} differs in {field}")
        before = old/"final"/(shot+".png")
        after = new/"day"/(shot+".png")
        sheet(before, after, (title+"　上一版", title+"　本轮"), new/(shot+"-pair.jpg"))
        verified[shot] = {"eye": right["eye"], "beforeSHA256": digest(before),
                          "afterSHA256": digest(after), "horizontalFov": right["horizontalFov"]}
    sheet(new/"power-off/look-down.png", new/"day/look-down.png",
          ("同一机位　岸电断开", "同一机位　岸电接通"), new/"power-pair.jpg")
    report = {"source": "Blender 5.2 native Cycles renders", "shippingVerified": False,
              "baselineSHA256": digest(old/"K01-freight-bridge.blend"),
              "candidateSHA256": digest(new/"K01-production-helm.blend"), "cameras": verified}
    (new/"comparison.json").write_text(json.dumps(report, indent=2, ensure_ascii=False),encoding="utf-8")
