"""Give the plated fried egg a thicker white while keeping its underside on the rice."""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import breakfast_model825 as prior
from breakfast_a_model import CX, CY, EX, EY, EW, EH, BOWL, DESK, geo, join, read, smooth
from meal_seat_b import face_key

OUT = geo.LAB / "Automation/Evidence/K01Breakfast826/model"
YOLK_RISE = .77


def puff(x,y,r):
    """Thickness added in cm, from softly set centre to the thin fried skirt."""
    a = math.atan2(y/EH,x/EW)
    # Different shoulders taper over different distances across the white.
    taper_span = .34+.045*math.sin(3*a+.35)+.048*math.cos(2*a-.55)
    taper = smooth((1.-r)/taper_span)
    lip = .065+.08*(.5+.5*math.sin(3*a+.6))+.032*(.5+.5*math.cos(7*a))
    rise = lip + (.58 + .055*math.cos(a+.7))*taper + .14*max(0.,1.-r)
    # Broad, shallow lobes in the albumen catch the existing cabin light.
    # Keep them away from the thin, already browned perimeter.
    for px,py,wx,wy,h in ((-2.25,-1.78,1.50,.90,.28),
                          (2.20,-2.28,1.15,.77,.31),
                          (-3.0,.90,1.18,.94,.17)):
        rise += h*math.exp(-((x-px)/wx)**2-((y-py)/wy)**2)*smooth((1.-r)/.14)
    # The existing yolk and its complete seating ring move up together.
    yolk_r = math.hypot((x-.45)/1.92,(y-.18)/1.75)
    outside = smooth((yolk_r-1.31)/.38)
    return YOLK_RISE+(rise-YOLK_RISE)*outside


def thicken(white):
    rim = read(prior.FINISH/"edge.json")["radii"]
    columns = defaultdict(list)
    for vertex in white.data.vertices:
        x,y = CX-vertex.co.x-EX,-CY-vertex.co.y-EY
        columns[x,y].append(vertex)
    assert all(len(pair)==2 for pair in columns.values())
    samples = defaultdict(list)
    for (x,y),pair in columns.items():
        lower,upper = sorted(pair,key=lambda v:v.co.z)
        old = upper.co.z-lower.co.z
        assert old>0
        a = math.atan2(y/EH,x/EW)
        k = (a/math.tau % 1)*len(rim)
        i = int(k)
        radius = rim[i]*(1-(k-i))+rim[(i+1)%len(rim)]*(k-i)
        r = math.hypot(x/EW,y/EH)/radius
        upper.co.z += puff(x,y,r)
        new = upper.co.z-lower.co.z
        if r<.42:
            samples["inner"].append((old,new))
        elif .59<r<.83 and math.sin(a)<-.40:
            samples["frontShoulder"].append((old,new))
        elif r>.995:
            samples["crispOuterLip"].append((old,new))
    white.data.update()
    return {k:{"measuredColumns":len(v),"medianMmBeforeAfter":np.round(10*np.median(v,axis=0),2).tolist()}
            for k,v in samples.items()}


def collider(obj):
    points,triangles = geo.geometry(obj)
    return BVHTree.FromPolygons(points.tolist(),triangles,all_triangles=True)


def build():
    old = read(prior.OUT/"geometry.json")
    editable = prior.OUT/old["editableScene"]
    assert geo.digest(editable)==old["blendSha256"]
    OUT.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(editable))
    bpy.context.preferences.filepaths.save_version=0
    desk = bpy.data.objects[DESK]
    white,yolk = (bpy.data.objects[n] for n in ("Breakfast-Egg-white","Breakfast-Egg-yolk"))
    assembled = [o for o in bpy.context.scene.objects if o.type=="MESH"
                 and (o==desk or not o.name.startswith("part_"))]
    unchanged = Counter()
    for obj in assembled:
        if obj not in (white,yolk):
            unchanged.update(face_key(obj))
    profile = thicken(white)
    for v in yolk.data.vertices:
        v.co.z += YOLK_RISE
    yolk.data.update()
    assert not collider(white).overlap(collider(bpy.data.objects[BOWL]))
    scene = OUT/"K01-Breakfast-Puffed-Egg.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    join(desk,[o for o in assembled if o != desk])
    base = old["assets"][DESK]
    mats = {m.name:m for m in desk.data.materials}
    slots = base["slots"]
    indices = [slots.index(desk.data.materials[f.material_index].name) for f in desk.data.polygons]
    desk.data.materials.clear()
    for name in slots:
        desk.data.materials.append(mats[name])
    for f,i in zip(desk.data.polygons,indices,strict=True):
        f.material_index=i
    assert not unchanged - face_key(desk)
    desk.data.calc_loop_triangles()
    counts=Counter(slots[t.material_index] for t in desk.data.loop_triangles)
    assert counts==base["sectionTrianglesBySlot"]
    geo.OUT=OUT
    assets=geo.export([desk])
    row=assets[DESK]
    assert row["bounds"]==base["bounds"] and row["slots"]==slots and row["triangles"]==base["triangles"]
    for k in ("sourceSlots","sourceTriangles","sourceUassetSha256","bindings","sectionTrianglesBySlot"):
        row[k]=base[k]
    row["sha256"]=geo.digest(OUT/"fbx/batch_001_part_00180.fbx")
    report=dict(assets=assets,editableScene=scene.name,blendSha256=geo.digest(scene),
                sourceBlendSha256=old["blendSha256"],foodColourSha256=old["foodColourSha256"],
                changedGroups=["Breakfast-Egg-white","Breakfast-Egg-yolk"],yolkLiftCm=YOLK_RISE,
                thickness=profile,preservedTriangles=unchanged.total())
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("Breakfast mesh",row["sha256"],profile,flush=True)


if __name__=="__main__":
    build()
