"""Compare the original source camera and the identical in-game camera at full aspect."""
from pathlib import Path
import argparse
import json
import math
import re
from PIL import Image, ImageDraw, ImageFont
from stage_client import OUT, REF, angles


def compare(name, directory, clean):
    captured=name+"-clean" if clean else name
    report = json.loads((directory / "phase-108.json").read_bytes())
    if not (report.get("actualPackagedClient") and report.get("passed")):
        raise ValueError("No accepted Shipping capture")
    expected = angles([name])[0]
    sample = next(row for row in report["presentationMetrics"]["samples"] if row["view"] == captured)
    if not math.isclose(sample["fov"], expected["fov"], abs_tol=0.001):
        raise ValueError("Capture FOV mismatch")
    vector=lambda text:[float(value) for value in re.findall(r"=(-?\d+(?:\.\d+)?)",text)]
    if math.dist(vector(sample["eye"]),expected["eye"])>.01:
        raise ValueError("Capture eye mismatch")
    pitch,yaw,roll=map(math.radians,vector(sample["rotation"]))
    aim=[math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)]
    axis=[a-b for a,b in zip(expected["target"],expected["eye"])]
    if abs(roll)>.0001 or math.dist(aim,[a/math.hypot(*axis) for a in axis])>.0001:
        raise ValueError("Capture orientation mismatch")
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 25)
    images = [Image.open(p).convert("RGB") for p in (REF / (name+".png"), directory / (captured+".png"))]
    result = Image.new("RGB", (1928, 591), (23, 27, 29))
    draw = ImageDraw.Draw(result)
    for i, (caption, image) in enumerate(zip(("可编辑模型 · 展示图", "红隼 · Shipping 实拍"), images)):
        if image.width*9 != image.height*16:
            raise ValueError("Unequal projection aspect")
        x = i * 968
        draw.text((x+12, 9), caption, fill=(232, 235, 231), font=font)
        result.paste(image.resize((960, 540), Image.Resampling.LANCZOS), (x, 51))
    result.save(directory / (name+"-comparison.jpg"), quality=94, subsampling=0)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",nargs="?",type=Path,default=OUT/"shipping/720")
    parser.add_argument("--clean",action="store_true")
    opts=parser.parse_args()
    for view in ("pilot-workspace", "over-shoulder", "heels"):
        compare(view, opts.directory,opts.clean)
