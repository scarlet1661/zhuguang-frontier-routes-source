"""Survey player-visible surfaces around the R23 cabin, including behind the pilot.

The coarse visibility grid locates surfaces for inspection. A planar pane or a
label with few triangles is not itself a modelling defect.
"""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import r24_cabin as cabin

LOOKS = {
    **{key:cabin.CAMERAS[key] for key in ("whole","rear","overhead","wall","seat-deck","port","stick","feet","joint")},
    "starboard-cabinet": ((645,21,160),(677,-220,131),82),
    "port-cabinet": ((645,-21,160),(677,220,131),82),
    "headliner-aft": ((609,0,159),(499,95,236),85),
    "hatch-crown": ((650,0,166),(653,.01,244),106),
    "port-window": ((720,-4,181),(840,175,180),79),
    "starboard-window": ((720,4,181),(840,-175,180),79),
    "seat-front": ((812,64,157),(706,0,117),80),
    "seat-back": ((591,50,151),(698,0,120),75),
    "starboard-hand": ((728,-8,166),(783,-98,125),75),
}


def survey():
    source = Path(bpy.data.filepath)
    if cabin.preview.digest(source) != cabin.OLD_SHA:
        raise ValueError("Expected the measured R23 baseline")
    table = cabin.read_json(cabin.preview.EVIDENCE/"K01HelmIntegration/native-r22/source-map.json")
    modules = {r["object"]:r for r in table["objects"]}
    plan = cabin.read_json(cabin.R23/"geometry-check-A.json")["changes"]
    for r in plan:
        if r["action"]=="remove":
            modules.pop(r["object"])
        else:
            modules[r["object"]] = {**modules.get(r["object"],{}),**r}
    for obj in bpy.context.scene.objects:
        if obj.hide_render or not obj.visible_camera or all(c.hide_render for c in obj.users_collection):
            obj.hide_set(True)
        # Exclude lighting stages and glass overlays when identifying solid hardware.
        if (any(c.name.startswith("Photographic stage") for c in obj.users_collection)
            or obj.name.startswith(("Transparency | front laminated pane","Side transparency | laminate"))):
            obj.hide_set(True)
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    rows = defaultdict(Counter)
    samples = {}
    for shot,(xyz,aim,angle) in LOOKS.items():
        eye = Vector(xyz)
        rotation = (Vector(aim)-eye).to_track_quat("-Z","Y")
        scale = math.tan(math.radians(angle)/2)
        totals = Counter()
        for j in range(54):
            for i in range(96):
                direction=rotation@Vector((((i+.5)/48-1)*scale,(1-(j+.5)/27)*scale*9/16,-1))
                hit,_,_,_,obj,_ = bpy.context.scene.ray_cast(graph,eye,direction.normalized(),distance=700)
                if hit:
                    name=obj.name
                    totals[name]+=1
                    rows[name][shot]+=1
        samples[shot]=dict(totals.most_common(12))
    count=Counter(r["module"] for r in modules.values())
    regions={}
    for name, shots in rows.items():
        region=modules.get(name,{}).get("module","retained ship or scene")
        regions.setdefault(region,[]).append((name,sum(shots.values())))
    doc=dict(sourceSHA256=cabin.OLD_SHA,installedModules=len(count),installObjectCount=len(modules),
             testedViews=len(LOOKS),distinctFirstHitObjects=len(rows),sampleGrid=[96,54],
             representativeHits=samples,
             visibleByModule={k:sorted(v,key=lambda r:-r[1])[:6] for k,v in regions.items()},
             scope="Fixed offline sightlines to visible geometry; a locator, not a perceptual score or a collision test.")
    cabin.OUT.mkdir(parents=True,exist_ok=True)
    cabin.save_json(cabin.OUT/"room-survey.json",doc)
    print(doc["testedViews"],doc["installObjectCount"],doc["distinctFirstHitObjects"])


def corner_probe():
    """Identify the dark triangular mark at the upper corner of the side glazing."""
    variant="r23" if Path(bpy.data.filepath).resolve()==cabin.R23/"K01-R23.blend" else "r24"
    if variant=="r24" and Path(bpy.data.filepath).resolve()!=cabin.CANDIDATE:
        raise ValueError("Unexpected source scene")
    scene=bpy.context.scene
    for obj in scene.objects:
        if obj.hide_render or not obj.visible_camera or all(c.hide_render for c in obj.users_collection):
            obj.hide_set(True)
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    eye,aim,fov=cabin.CAMERAS["wind-joint"]
    eye=Vector(eye)
    rot=(Vector(aim)-eye).to_track_quat("-Z","Y")
    scale=math.tan(math.radians(fov)/2)
    hits=[]
    through=[]
    for y in range(653,674,2):
        for x in range(487,514,2):
            direction=rot@Vector((((x+.5)/960-1)*scale,(1-(y+.5)/540)*scale*9/16,-1))
            hit,point,norm,face,obj,_=scene.ray_cast(graph,eye,direction.normalized(),distance=2000)
            if not hit:
                hits.append([x,y,None])
                continue
            mesh=obj.evaluated_get(graph).data
            material=mesh.materials[mesh.polygons[face].material_index].name if obj.type=="MESH" and mesh.materials else None
            hits.append([x,y,obj.name,material,face,round((point-eye).length,4),
                         [round(q,3) for q in norm]])
            if obj.name.startswith("Side transparency"):
                through.append((x,y,obj,direction.normalized()))
    for obj in {o for _,_,o,_ in through}:
        obj.hide_set(True)
    bpy.context.view_layer.update()
    backing=[]
    for x,y,_,direction in through:
        hit,point,_,face,obj,_=scene.ray_cast(graph,eye,direction,distance=600)
        backing.append([x,y,obj.name if hit else None,face,round((point-eye).length,3) if hit else None])
    path=cabin.OUT/("windscreen-corner-"+variant+".json")
    cabin.save_json(path,dict(sourceSHA256=cabin.preview.digest(Path(bpy.data.filepath)),
                              image="wind-joint",scope="unannotated player-ray pixel centres",hits=hits,behindLaminate=backing))
    print("CORNER",variant,Counter((r[2],r[3]) for r in hits if r[2]))
    print("BEHIND_LAMINATE",Counter(r[2] for r in backing))


if __name__=="__main__":
    if "--corner" in sys.argv:
        corner_probe()
    else:
        survey()
