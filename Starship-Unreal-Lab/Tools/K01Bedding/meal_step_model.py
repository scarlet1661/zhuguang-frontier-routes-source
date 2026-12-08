"""Kestrel mess desk B: one swept worktop, built-in cupboard and working leaf.

All design coordinates are absolute UE ship centimetres; export preserves each
existing component origin. The upper and lower landings share one sectional mesh.
"""
from pathlib import Path
import json
import math
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo
from galley_dining_meal_b import rect_levels

ROOT = geo.STUDY / "galley-dining-b"
OUT = ROOT / "stepped-cabinet/model"
IDS = ["part_00180", "part_00181", "part_01362", "part_01363", "part_01364"]
PAINT, RIM, LINER = "mat_0031", "mat_0233", "mat_0020"
SHADOW, ALLOY = "mat_0000", "mat_0002"
PIVOT = np.array([388.4,208.2,6.0])
DOOR_ANGLE = 84.
FIXED = []


def landing(x):
    t = min(1., max(0., (x-286.)/39.))
    s = t*t*t*(10.-15.*t+6.*t*t)
    round_end = max(3.2-(x-165.), 3.2-(391.5-x), 0.)
    inset = 3.2-math.sqrt(max(0.,3.2**2-round_end**2))
    return 200.+8.*s+inset, 310.-21.*s-inset, 86.75-16.75*s


def slab_xy(p, b, z0, z1, mat, rad=.27):
    inset = min(rad*.45,(z1-z0)*.24)
    rect_levels(p, b, [(z0,inset),(z0+inset*.45,inset*.22),(z0+inset,0.),
                        (z1-inset,0.),(z1-inset*.45,inset*.22),(z1,inset)], mat, rad)


def fixed(name, bounds):
    x0,x1,y0,y1,z0,z1 = bounds
    FIXED.append(dict(name=name, min=[x0,y0,z0], max=[x1,y1,z1]))


def worktop():
    p=geo.Part(IDS[0])
    # The perimeter has an integral rolled front and rear folded edge. Each
    # corresponding point follows the same spline through the height change.
    xs=sorted(set([165.,165.16,165.64,166.43,167.26,168.2,172.,202.,252.,282.,
                   *np.linspace(286.,325.,35).tolist(),350.,381.,388.3,389.25,390.32,391.,391.34,391.5]))
    ring_indices=[]
    for x in xs:
        f,b,z=landing(x)
        section=[(f+.98,z),(f+.53,z-.08),(f+.17,z-.26),(f,z-.55),
                 (f,z-1.30),(f+.06,z-1.49),(f+.12,z-2.1),(f+.30,z-2.54),(f+.70,z-2.8),
                 (b-.70,z-2.8),(b-.3,z-2.54),(b-.12,z-2.1),(b-.06,z-1.49),
                 (b,z-1.30),(b,z-.55),(b-.17,z-.26),(b-.53,z-.08),(b-.98,z)]
        ring_indices.append(p.loop([(x,y,h) for y,h in section]))
    band=[PAINT,PAINT,PAINT,RIM,RIM,RIM,RIM,RIM,"mat_0020",RIM,RIM,RIM,RIM,RIM,PAINT,PAINT,PAINT,PAINT]
    for left,right in zip(ring_indices,ring_indices[1:]):
        for i,mat in enumerate(band):
            j=(i+1)%len(left)
            p.face([left[i],left[j],right[j],right[i]],mat)
    p.face(ring_indices[0][::-1],PAINT)
    p.face(ring_indices[-1],PAINT)
    # The two original fold-down seat links end at the old tabletop's underside.
    for x in (203.7,252.3):
        slab_xy(p,(x-3.,x+3.,220.5,246.),77.21,83.99,RIM,.60)
    return p,xs


def cabinet():
    p=geo.Part(IDS[1])
    bounds=[("leftSide",(315.5,318.10,208.9,288.5,5.3,67.2)),
            ("hingeSide",(388.70,390.50,208.9,288.5,5.3,67.2)),
            ("innerBack",(318.10,388.70,286.0,288.5,6.8,67.2))]
    for name,b in bounds:
        fixed(name,b)
        x0,x1,y0,y1,z0,z1=b
        slab_xy(p,(x0,x1,y0,y1),z0,z1,("mat_0019" if name=="innerBack" else PAINT),.38)
    # Folded side closes the top shoulder right up to the underside: no floating worktop.
    q=[(x,landing(x)[2]-2.8) for x in [315.65,316.3,317.4,318.0]]
    left=p.loop([(x,209.15,z) for x,z in q]+[(318.,209.15,67.11),(315.65,209.15,67.11)])
    right=p.loop([(x,288.1,z) for x,z in q]+[(318.,288.1,67.11),(315.65,288.1,67.11)])
    p.face(left,PAINT); p.face(right[::-1],PAINT)
    for i in range(len(left)):
        j=(i+1)%len(left);p.face([left[i],left[j],right[j],right[i]],PAINT)
    return p


def cabinet_door():
    p=geo.Part(IDS[2])
    def rounded(bounds,r,y):
        return geo.plane(geo.ring(*bounds,r),y)
    outline=(318.98,387.82,8.5,62.9)
    def edge(delta,y):
        a,b,c,d=outline
        return rounded((a+delta,b-delta,c+delta,d-delta),1.35-delta,y)
    # Stamped finger cup: a real hole in the skin, rolled opening and recessed cup back.
    def mouth(delta,y):
        return rounded((321.5+delta,335.2-delta,46.2+delta,52.6-delta),1.65-delta,y)
    profiles=[edge(.25,208.32),edge(.07,208.38),edge(0.,208.59),edge(0.,209.50),
              edge(.08,209.67),edge(.24,209.76),mouth(-.1,209.76),mouth(-.1,208.85),
              mouth(-.04,208.48),mouth(0.,208.32)]
    p.loft(profiles,PAINT,True,False,[PAINT]*5+[RIM,RIM,RIM,RIM,PAINT])
    recess=[mouth(.01,208.34),mouth(.32,208.58),mouth(.41,209.0),mouth(.47,210.4),
            mouth(.70,211.7),mouth(1.,212.16)]
    p.loft(recess,RIM,False,False,[RIM,RIM,RIM,SHADOW,SHADOW])
    p.face(p.loop(recess[-1]),SHADOW)
    # Original warm insulator retained solely on the back of the cup as a bumper.
    slab_xy(p,(325.1,331.6,212.19,212.57),49.1,49.8,"mat_0012",.15)
    return p


def shelves():
    p=geo.Part(IDS[3])
    for i,z in enumerate((27.1,46.3)):
        fixed("shelf"+str(i+1),(318.15,388.61,214.5,285.92,z-1.18,z))
        slab_xy(p,(318.15,388.61,214.5,285.92),z-1.18,z,LINER,.35)
        for x in (318.2,387.83):
            slab_xy(p,(x,x+.68,219.5,282.),z-2.55,z-1.18,RIM,.24)
        # Two tucked-in anti-rattle pads where the shelf meets its back stops.
        for x in (321.,383.):
            slab_xy(p,(x,x+1.6,285.34,285.83),z+.01,z+.17,"mat_0012",.18)
    return p


def kick_and_frame():
    p=geo.Part(IDS[4])
    elements=[("setbackPlinth",(317.45,388.6,213.1,286.15,1.65,6.02),SHADOW),
              ("cupboardFloor",(315.8,390.25,208.82,288.10,5.91,7.86),LINER),
              ("upperJamb",(318.05,388.75,208.86,215.1,63.63,67.22),PAINT),
              ("leftJamb",(318.06,318.60,208.86,214.1,7.86,63.64),RIM),
              ("rightJamb",(388.22,388.76,208.86,214.1,7.86,63.64),RIM)]
    for name,b,mat in elements:
        fixed(name,b)
        x0,x1,y0,y1,z0,z1=b
        slab_xy(p,(x0,x1,y0,y1),z0,z1,mat,min(.32,(x1-x0)*.35))
    # Two concealed hinge leaves fasten to the fixed right jamb behind the closed front.
    for z in (16.,56.):
        slab_xy(p,(388.22,388.67,210.12,213.47),z-.84,z+.84,ALLOY,.13)
    return p


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=ROOT/"meal/model/K01-crew-desk-meal-B.blend"
    source_record=json.loads((source.parent/"geometry.json").read_bytes())
    assert geo.digest(source)==source_record["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    old={k:bpy.data.objects[k] for k in IDS}
    uv_names=[v.name for v in old[IDS[0]].data.uv_layers]
    unchanged=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name not in IDS]
    assert len(unchanged)==6,[o.name for o in unchanged]
    for o in old.values():bpy.data.objects.remove(o,do_unlink=True)
    top,xs=worktop()
    new=[p.object() for p in (top,cabinet(),cabinet_door(),shelves(),kick_and_frame())]
    for o in new:
        for uv,name in zip(o.data.uv_layers,uv_names,strict=True):uv.name=name
    contact=dict(tableStations=[[x,*landing(x)] for x in xs],tableThickness=2.8,cabinetBoxes=FIXED)
    (OUT/"fixed-contact.json").write_text(json.dumps(contact,indent=2),encoding="utf8")
    meshes={o.name:geo.geometry(o) for o in new+unchanged}
    p,f=meshes[IDS[2]]; sweep=[]
    fixed_trees={k:BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
                 for k,(v,t) in meshes.items() if k!=IDS[2]}
    for deg in range(int(DOOR_ANGLE)+1):
        x,y,z=(p-PIVOT).T
        s,c=math.sin(math.radians(deg)),math.cos(math.radians(deg))
        posed=np.stack((c*x-s*y,s*x+c*y,z),axis=1)+PIVOT
        bvh=BVHTree.FromPolygons(posed.tolist(),f,all_triangles=True)
        for k,tree in fixed_trees.items():
            crossed=len(bvh.overlap(tree))
            assert not crossed,(deg,k,crossed)
        if deg in (0,42,84):sweep.append(dict(degrees=deg,boundsShipCm=[posed.min(0).tolist(),posed.max(0).tolist()]))
    editable=OUT/"K01-Mess-Stepped-Cabinet-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    bpy.ops.object.select_all(action="DESELECT")
    for o in (new[0],*unchanged):o.select_set(True)
    bpy.context.view_layer.objects.active=new[0];bpy.ops.object.join()
    geo.OUT=OUT
    meta=geo.export(new)
    for r in meta.values():r["sha256"]=geo.digest(OUT/"fbx"/(Path(r["asset"]).name+".fbx"))
    report=dict(design="Continuous stepped dining worktop and fixed provision cupboard B",
                baseBlendSha256=geo.digest(source),blendSha256=geo.digest(editable),assets=meta,
                hingesShipCm={IDS[2]:[PIVOT.tolist(),[0,0,1],DOOR_ANGLE]},
                sweep=dict(samples=85,triangleCrossings=0,checked=list(fixed_trees),poseBounds=sweep),
                carriedFromMealB=[o for o in meshes if o not in IDS],desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("EXPORTED",[(k,v["triangles"]) for k,v in meta.items()],flush=True)


if __name__=="__main__":
    main()
