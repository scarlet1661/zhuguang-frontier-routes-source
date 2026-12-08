"""Trace the three installed bolster piping meshes in the actual aisle camera."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import berth_fold_clearance as rays
from berth_header_rays import overlay

out = rays.STUDY / "berth-reading-zone-b"
sys.path.insert(0, str(next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py")).parent))
manifest = rays.read(rays.ROOT / "SourceData/import-manifest.json")
rows = {r["id"]:r for r in manifest["parts"] + manifest["labels"]}
mesh, _ = rays.select_geometry(True)
arcs = ["part_01412","part_01413","part_01414"]
for group in ("berth-shelf-fold-a/fixture-correction", "berth-header-plain-a",
              "berth-header-fabric-continuous","berth-reading-zone-b"):
    folder = rays.STUDY / group
    for key in rays.read(folder/"geometry.json").get("retiredIds",[]):
        if key not in arcs:
            mesh.pop(key, None)
    overlay(mesh, folder/"fbx",rows)
scene = rays.Scene(mesh)
eye = np.array([0,15,160.])
f = np.array([210,-234,98.])-eye
f /= np.linalg.norm(f)
r = np.cross([0,0,1],f); r /= np.linalg.norm(r)
u = np.cross(f,r)
k = 640./np.tan(np.deg2rad(38))
pixels = {a:[] for a in arcs}
for y in range(189,280):
    for x in range(405,751):
        d = f+(x+.5-640)/k*r+(360-y-.5)/k*u
        hit = scene.cast(eye,eye+600.*d)
        if hit[0] in pixels:
            pixels[hit[0]].append((x,y))
report={}
for a, pts in pixels.items():
    xy=np.array(pts); assert len(pts)>50,(a,len(pts))
    top=xy[xy[:,1]<=xy[:,1].min()+1]
    sample=top[len(top)//2]
    report[a] = dict(asset=rows[a]["fbx"], slots=rows[a]["slots"],visiblePixels=len(pts),
                     bounds=[xy.min(0).tolist(),xy.max(0).tolist()], firstHitAislePixel=sample.tolist())
(out/"right/first-pass-arc-owners.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print("ACTUAL ORIGINAL FBX AISLE TRACE",report)
