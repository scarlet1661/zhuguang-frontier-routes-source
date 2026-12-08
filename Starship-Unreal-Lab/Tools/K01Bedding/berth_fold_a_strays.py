"""Identify unchanged authored meshes crossing the folded shelf in the first Shipping A aisle image."""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import berth_fold_clearance as audit

addon = next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
sys.path.insert(0, str(addon.parent))
mesh, changed = audit.select_geometry(True)
origin = np.array([0.,15.,160.])
forward = np.array([210.,-234.,98.])-origin
forward /= np.linalg.norm(forward)
right = np.cross([0,0,1],forward)
right /= np.linalg.norm(right)
up = np.cross(forward,right)
focal = 640/np.tan(np.radians(38))
areas = dict(leftPost=[(x,y) for x in (605,607,609) for y in (106,111,120,135,145,159)],
             across=[(x,y) for x in range(620,746,5) for y in (168,170,172,174)],
             nearPost=[(x,y) for x in (743,744,745,746) for y in (130,140,148,155,162)],
             farWhite=[(x,y) for x in (820,821,822) for y in (135,146,157,164)],
             wallTab=[(x,y) for x in (484,486,488) for y in (135,139,142)])
scene = audit.Scene(mesh)
sources = audit.read(audit.ROOT/"SourceData/import-manifest.json")
rows = {r["id"]:r for r in sources["parts"]+sources["labels"]}
output = {}
spans = {}
for name in ("part_01410", "part_02647", "part_02648"):
    pts = mesh[name][0]-origin
    xy = np.column_stack((640+focal*(pts@right)/(pts@forward), 360-focal*(pts@up)/(pts@forward)))
    spans[name] = [list(np.round(xy.min(axis=0),2)),list(np.round(xy.max(axis=0),2))]
    sampled = {}
    for x in (607,625,650,675,700,725,742,750,821):
        ys = []
        for y in range(85,186):
            dir = forward+(x+.5-640)/focal*right-(y+.5-360)/focal*up
            hit, _, _ = scene.cast(origin,origin+dir*1200)
            if hit == name:
                ys.append(y)
        if ys: sampled[x] = [min(ys),max(ys),len(ys)]
    spans[name].append(sampled)
output["projectedExtentsAndCrossSections"] = spans
for tag, pts in areas.items():
    owners = Counter()
    for x, y in pts:
        ray = forward+(x+.5-640)/focal*right-(y+.5-360)/focal*up
        owner, _, hit = scene.cast(origin, origin+ray*1200)
        owners[owner or "miss"]+=1
    output[tag] = {owner:dict(samples=n,name=rows.get(owner,{}).get("name"),source=rows.get(owner,{}).get("sourcePath"))
                   for owner,n in owners.most_common()}
print(json.dumps(output, ensure_ascii=False, indent=2),flush=True)
(audit.OUT/"stray-first-hits.json").write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n",encoding="utf8")
