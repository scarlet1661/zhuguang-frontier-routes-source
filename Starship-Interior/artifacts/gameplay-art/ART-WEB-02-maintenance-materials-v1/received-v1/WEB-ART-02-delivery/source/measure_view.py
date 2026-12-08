#!/usr/bin/env python3
"""同灯光分材质统计（作者自检，非美学评分）。调用包内 tools/preview.py 的同一相机与灯光，
按槽位生成遮罩，统计主视图与 160px 缩略尺度下各材质的平均亮度（sRGB 灰度）与面内起伏（标准差）。
运行：python source/measure_view.py --input <WEB-ART-02-input> --textures textures [--textures2 <基线贴图目录>]
依赖：numpy、Pillow；不修改 preview.py。"""
import argparse, importlib.util, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

def load_tool(inp):
    spec = importlib.util.spec_from_file_location("wa02_preview", inp / "tools" / "preview.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

VIEWS = {"kit": ([95, 68, 68], [1, 0, 7], 63), "insert": ([126, 68, 140], [0, 0, 94], 78)}  # 与 preview.py 相同

def masks(P, inp, faces, view):
    base = P.read(inp / "models/baseline-materials.json"); out = {}
    for slot in base:
        mats = {k: dict(linearBaseColor=[1, 1, 1] if k == slot else [0, 0, 0], roughness=1.0, metallic=0) for k in base}
        im = np.asarray(P.render(faces, mats, *VIEWS[view]), float)
        out[slot] = im.mean(-1) > 60
    return out

def stats(P, inp, tex, M, faces, view, ref_hp=None):
    mats = P.materials(inp, tex)
    im = P.render(faces, mats, *VIEWS[view])
    g = np.asarray(im.convert("L"), float)
    small = np.asarray(im.resize((160, 123), Image.Resampling.LANCZOS).convert("L"), float)
    blur = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(4)), float)
    hp = g - blur  # 局部细节（约 1 cm 以下）
    res = {}
    for slot, m in M.items():
        if m.sum() < 50: continue
        ms = np.asarray(Image.fromarray(np.uint8(m * 255)).resize((160, 123), Image.Resampling.BILINEAR)) > 250
        er = np.asarray(Image.fromarray(np.uint8(m * 255)).filter(ImageFilter.MinFilter(7))) > 128
        res[slot] = dict(px=int(m.sum()), mean=round(float(g[m].mean()), 1), std=round(float(g[m].std()), 2),
                         detail=round(float(hp[er].std()), 2) if er.any() else None,
                         addedDetail=round(float((hp - ref_hp)[er].std()), 2) if ref_hp is not None and er.any() else None,
                         mean160=round(float(small[ms].mean()), 1) if ms.any() else None)
    return res, hp

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--input", type=Path, required=True)
    a.add_argument("--textures", type=Path, required=True); a.add_argument("--textures2", type=Path)
    a = a.parse_args(); P = load_tool(a.input)
    kit = P.read(a.input / "models/repair_kit.json")["triangles"]
    drawer = P.read(a.input / "models/drawer_insert.json")["triangles"]
    scenes = {"kit": kit, "insert": drawer + P.translated(kit, [.2, 0, 73.4]) + P.translated(kit, [.2, 0, 95.4])}
    out = {}
    for view, faces in scenes.items():
        M = masks(P, a.input, faces, view); o = {}
        ref = None
        if a.textures2:
            o["baseline"], ref = stats(P, a.input, a.textures2, M, faces, view)
        o["candidate"], _ = stats(P, a.input, a.textures, M, faces, view, ref)
        out[view] = o
    print(json.dumps(out, ensure_ascii=False, indent=1))
