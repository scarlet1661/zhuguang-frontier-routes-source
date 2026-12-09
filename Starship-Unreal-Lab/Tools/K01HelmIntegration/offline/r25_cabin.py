"""Build the R25 cabin on top of the accepted R24 scene and record its manifests."""
import argparse
import importlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

R24 = room.OUT
OUT = R24.parent / "R25"
SOURCE = R24 / "K01-R24.blend"
CANDIDATE = OUT / "K01-R25.blend"
R22 = room.preview.EVIDENCE / "K01HelmIntegration/craft-r22/assembly.json"
BASE_SHA = "3db86baf8fee3e4ee08e27312b41525341ee84da21a92e2ff531b82653425362"


def build():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("R25 requires the accepted R24 scene")
    if room.preview.digest(SOURCE) != BASE_SHA:
        raise ValueError("R24 baseline differs from the accepted revision")
    room.preview.select_visor(False)
    unify_rows, slots = importlib.import_module("r25_unify").build()
    detail_rows = importlib.import_module("r25_detail").build()
    bpy.context.view_layer.update()
    rows = unify_rows + detail_rows
    base = room.read_json(R22)
    bpy.context.preferences.filepaths.save_version = 0
    OUT.mkdir(parents=True, exist_ok=True)
    temporary = CANDIDATE.with_name("new-K01-R25.blend")
    if temporary.exists():
        raise ValueError("Unfinished previous save")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary), compress=True)
    os.replace(temporary, CANDIDATE)
    ident = room.preview.digest(CANDIDATE)
    for variant in ("A", "B"):
        previous = room.read_json(R24 / f"assembly-{variant}.json")
        if previous["sha256"] != BASE_SHA:
            raise ValueError("Wrong R24 assembly for the R25 merge")
        changes = room.merge_changes(previous["changes"], rows)
        room.save_json(OUT / f"assembly-{variant}.json",
                       dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                            baseSourceSHA256=BASE_SHA, changes=changes, variant=variant,
                            defaultVariant="A", requiresSelectionBeforeExport=variant != "A",
                            previewBaselineSHA256=BASE_SHA,
                            retireVisuals=base["retireVisuals"]))
    room.save_json(OUT / "changes-r25.json",
                   dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                        baseSourceSHA256=BASE_SHA,
                        changes=rows, slots=slots,
                        authorship={name: room.preview.digest(HERE / (name + ".py"))
                                    for name in ("r25_unify", "r25_detail")}))
    print("R25", ident, len(rows))


def photograph(names):
    room.OUT = OUT
    room.CANDIDATE = CANDIDATE
    room.photograph(names, False)


def compare(names, path):
    """Pair the accepted R24 frames with the R25 frames, requiring identical optics."""
    from PIL import Image, ImageDraw, ImageFont
    r24 = R24 / "renders-3db86baf8fee"
    ident = room.preview.digest(CANDIDATE)
    r25 = OUT / ("renders-" + ident[:12])
    a = room.read_json(r24 / "frames.json")
    b = room.read_json(r25 / "frames.json")
    if b["sourceSHA256"] != ident:
        raise ValueError("R25 frames belong to another scene")
    labels = {"whole": "整舱", "rear": "后门", "wall": "右壁风口", "joint": "主屏提手",
              "overhead": "顶棚", "feet": "脚舱", "seat-deck": "座椅", "stick": "操纵杆"}
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, len(names) * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, name in enumerate(names):
        x24, x25 = a["frames"][name], b["frames"][name]
        if any(x24[k] != x25[k] for k in ("eye", "aim", "fov")):
            raise ValueError("Different cameras: " + name)
        for j, (folder, tag, frame) in enumerate(((r24, "R24 已验", x24), (r25, "R25 统一材质", x25))):
            src = folder / (name + ".png")
            if room.preview.digest(src) != frame["sha256"]:
                raise ValueError("Frame identity changed: " + str(src))
            x, y = j * w, i * (h + caption)
            with Image.open(src) as img:
                if img.size != (1920, 1080):
                    raise ValueError("Expected the full 1080p frame")
                canvas.paste(img.convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y + caption))
            draw.text((x + 12, y + 5), f"{tag}　{labels.get(name, name)}　·　离线渲染",
                      font=font, fill=(224, 230, 225))
    canvas.save(OUT / path, quality=94, subsampling=0)


if __name__ == "__main__":
    build()
