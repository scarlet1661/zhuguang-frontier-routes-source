"""Identify pixels occupied by the new fixed rear well fairing at the Shipping eye."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from side_probe import eye,forward,right,up,focal,LAB,rows,source

family=HERE.parent
source_parts={}
omit=set()
for area in ("shoulder","stern","forward","gear"):
    manifest=json.loads((family/area/"manifest.json").read_bytes())
    omit.update(manifest.get("hideVisualIds",[]))
    for key,spec in manifest["parts"].items():
        source_parts[key]=source.batch_models(family/area/spec["fbx"],{key})[key]
groups={}
for key,r in rows.items():
    if key in source_parts or key in omit or r["kind"]!="visual":continue
    if r["boundsMin"][0]<-300 and r["boundsMax"][0]>-1100 and r["boundsMin"][2]<180:
        groups.setdefault(r["fbx"],set()).add(key)
for batch,keys in groups.items():
    source_parts.update(source.batch_models(LAB/"SourceData/FBX"/batch,keys))
geo=[];tags=[]
manifest=json.loads((HERE/"manifest.json").read_bytes())
for key,m in source_parts.items():
    tri=(m["V"]*[100,-100,100]+rows.get(key,{"origin":[0,0,0]})["origin"])[m["corners"][source.triangles(m)]]
    labels=np.zeros(len(tri),bool)
    if key==manifest["part"]:
        feature=manifest["features"]["starboard_rear_gear_fairing"]
        f=feature["firstTriangle"];labels[f:f+feature["triangles"]]=True
    geo.append(tri);tags.extend(labels)
pts=np.concatenate(geo).reshape(-1,3)
bvh=BVHTree.FromPolygons(pts.tolist(),np.arange(len(pts)).reshape(-1,3).tolist(),all_triangles=True)
pixels=[];origin=Vector(eye)
for y in range(584,698):
    for x in range(438,700):
        aim=forward+right*(x+.5-960)/focal-up*(y+.5-540)/focal
        point,_,idx,_=bvh.ray_cast(origin,Vector(aim),5000)
        if idx is not None and tags[idx]:pixels.append((x,y))
xy=np.array(pixels);assert len(xy)>800
summary={"resolution":[1920,1080],"source":"haven-glass registered camera, source-mesh depth",
         "visibleAfterOtherShipMeshes":len(xy),"pixelBounds":[xy.min(0).tolist(),xy.max(0).tolist()]}
(HERE/"rear-projection.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
print(summary)
