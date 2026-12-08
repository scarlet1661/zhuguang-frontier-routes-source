"""Board-slot B for the port galley return. Construction coordinates are ship centimetres."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import galley_berth_pocket_model as pocket
from sliding_fronts import Part, digest, export, geometry, plane, ring

geo = pocket.geo
ROOT = geo.STUDY / "galley-berth-pocket-c"
SOURCE = ROOT / "fitted/model"
OUT = ROOT / "board-rack-b/model"
TAN, SAGE = "mat_0116", "mat_0001"
SHELL, LINER, TOE, RUBBER = "mat_0020", "mat_0130", "mat_0233", "mat_0000"
METAL = "mat_0002"
FRONT = -203.
BACK = -254.
LEFT, RIGHT = -190.45, -149.60
FLOOR = 15.
BOARD_VECTOR = (.30, -math.sqrt(1.-.30**2))
BOARD_NORMAL = (-BOARD_VECTOR[1],BOARD_VECTOR[0])


def sheet_loop(x0,x1,z0,z1,r,y):
    return plane(ring(x0,x1,z0,z1,r,4),y)


def rack():
    r=Part("B-Rack")
    # A brake-formed flush mounting frame and returned reveal, open to the aisle.
    def section(xin,zin,rad,y):
        return sheet_loop(LEFT+xin,RIGHT-xin,FLOOR-.9+zin,99.6-zin,rad,y)
    r.loft([section(0,0,1.9,FRONT-.85),section(.02,.03,1.88,FRONT-.25),
            section(.24,.22,1.67,FRONT),section(1.15,1.10,1.04,FRONT),
            section(1.35,1.28,.90,FRONT-.21),section(1.35,1.28,.90,FRONT-2.3),
            section(.08,.09,1.83,FRONT-2.3)],SHELL)
    # Sheet sides and pan continue from the reveal without a second front face.
    r.box(LEFT+.2,LEFT+.86,BACK-.55,FRONT-2.31,FLOOR,99.06,SHELL)
    r.box(RIGHT-.86,RIGHT-.2,BACK-.55,FRONT-2.31,FLOOR,99.06,SHELL)
    r.box(LEFT+.86,RIGHT-.86,BACK-.58,BACK,FLOOR,99.06,SHELL)
    r.box(LEFT+.86,RIGHT-.86,BACK,FRONT-2.31,FLOOR-.68,FLOOR,SHELL)
    r.box(LEFT+.86,RIGHT-.86,BACK,FRONT-2.31,98.45,99.06,SHELL)
    # Setback matches the plinth under the two big galley doors. Small shoes
    # bridge to the counter underside between the two existing reinforcing clips.
    r.slab((LEFT+.3,RIGHT-.4,1.67,FLOOR-.70),FRONT-4.4,BACK+.7,.65,.22,TOE)
    for x in (LEFT+.49,RIGHT-2.72):
        for y in (-213.,-247.):
            r.box(x,x+2.20,y-1.90,y+1.90,99.05,106.15,SHELL)
    # Side flanges attach the reveal to the wall; the door hinge and sweep
    # are on the opposite side, beyond the fixed galley carcass.
    for z in (21.,85.):
        r.box(-190.81,LEFT+.40,-211.,-207.,z,z+4,SHELL)
    return r


def along(origin,u,n,z):
    return (origin[0]+u*BOARD_VECTOR[0]+n*BOARD_NORMAL[0],
            origin[1]+u*BOARD_VECTOR[1]+n*BOARD_NORMAL[1],z)


def board(name,origin,width,height,thickness,finish):
    p=Part(name)
    hole=(5.6,height-6.4)
    radius=2.48
    bottom=FLOOR+1.24
    n=24
    def rim(inset,depth):
        outline=ring(inset,width-inset,inset,height-inset,4.1-inset,6)
        split=[]
        for i,point in enumerate(outline):
            end=outline[(i+1)%len(outline)]
            split.append(point)
            if (point[1]-hole[1])*(end[1]-hole[1])<0:
                assert abs(point[0]-end[0])<.0001
                split.append((point[0],hole[1]))
        ids=p.loop([along(origin,u,depth,bottom+h) for u,h in split])
        left,right=(next(i for i,(u,h) in enumerate(split) if abs(h-hole[1])<.00001 and abs(u-side)<.0001)
                    for side in (inset,width-inset))
        return ids,left,right
    def bore(inset,depth):
        return p.loop([along(origin,hole[0]+(radius+inset)*math.cos(i*math.tau/n),depth,
                        bottom+hole[1]+(radius+inset)*math.sin(i*math.tau/n)) for i in range(n)])
    def bridge(a,b):
        for i in range(len(a)):
            j=(i+1)%len(a)
            p.face((a[i],a[j],b[j],b[i]),finish)
    half=thickness/2
    outer=[rim(v,d) for v,d in ((.34,half),(.10,half-.06),(0,half-.29),(0,-half+.29),(.10,-half+.06),(.34,-half))]
    inner=[bore(v,d) for v,d in ((.24,half),(0,half-.22),(0,-half+.22),(.24,-half))]
    for a,b in zip(outer,outer[1:]):bridge(a[0],b[0])
    for a,b in zip(inner,inner[1:]):bridge(a,b)
    for (loop,left,right),h in ((outer[0],inner[0]),(outer[-1],inner[-1])):
        # The horizontal split through the bore creates two simple planar faces.
        p.face(loop[right:]+loop[:left+1]+h[:n//2+1][::-1],finish)
        p.face(loop[left:right+1]+[h[0],*h[n//2:][::-1]],finish)
    return p


LARGE=(-185.8,-207.45)
SMALL=(-170.9,-207.15)


def guides():
    p=Part("B-Board-Saddles")
    # Two low drainable U saddles per board. The centre runner is a visible
    # short divider, leaving both hand holes unobstructed.
    for origin,length,thickness in ((LARGE,35.2,2.75),(SMALL,29.5,2.2)):
        half=thickness/2+.36
        for start in (1.3,length-7.0):
            cross=[(-half-.51,FLOOR+.04),(half+.51,FLOOR+.04),
                   (half+.51,FLOOR+2.94),(half+.42,FLOOR+3.11),(half,FLOOR+3.11),
                   (half,FLOOR+1.24),(-half,FLOOR+1.24),(-half,FLOOR+3.11),
                   (-half-.42,FLOOR+3.11),(-half-.51,FLOOR+2.94)]
            p.loft([[along(origin,u,a,z) for a,z in cross] for u in (start,start+5.5)],RUBBER,False,True)
    q=[(-1.38,FLOOR+.04),(.47,FLOOR+.04),(.45,FLOOR+16.8),
       (.18,FLOOR+17.),(-.12,FLOOR+16.85),(-.16,FLOOR+1.02),(-1.38,FLOOR+1.02)]
    p.loft([[along((-178.0,-209.),u,n,z) for n,z in q] for u in (0,30)],SHELL,False,True)
    return p


def keeper():
    p=Part("B-Keeper")
    def pad(bounds,front,back,r,b,mat):
        x0,x1,z0,z1=bounds
        p.loft([plane(ring(x0+i,x1-i,z0+i,z1-i,r-i,2),y)
                for i,y in ((b,front),(0,front-b),(0,back+b),(b,back))],mat,False,True)
    # A pivoted retention bail across the lower third, with an accessible
    # thumb latch at the opposite end. Both keeper ends land on the frame sides.
    axisx=LEFT+1.8
    pad((axisx-.2,RIGHT-2.28,37.7,42.1),FRONT+.72,FRONT-.66,.93,.18,SHELL)
    pad((axisx-.25,RIGHT-2.05,38.3,41.43),FRONT-.60,FRONT-1.27,.55,.16,RUBBER)
    for z0,z1,radius in ((36.6,38.27,1.31),(38.30,41.62,1.25),(41.65,43.35,1.31)):
        p.loft([[(axisx+radius*math.cos(i*math.tau/16),FRONT+.08+radius*math.sin(i*math.tau/16),z)
                 for i in range(16)] for z in (z0,z1)],METAL,False,True)
    for z in (36.74,42.47):
        pad((LEFT+.22,axisx+.21,z,z+.65),FRONT+.34,FRONT-.55,.31,.10,SHELL)
    pad((RIGHT-4.42,RIGHT-.49,37.52,42.31),FRONT+.10,FRONT-.74,.65,.18,SHELL)
    pad((RIGHT-4.20,RIGHT-.91,38.25,41.55),FRONT+1.10,FRONT+.12,.70,.21,METAL)
    pad((RIGHT-3.82,RIGHT-1.51,38.68,41.05),FRONT+1.38,FRONT+1.10,.39,.10,RUBBER)
    return p


def main():
    prior=json.loads((SOURCE/"geometry.json").read_bytes())
    blend=SOURCE/"K01-Galley-Berth-Pocket-C.blend"
    assert digest(blend)==prior["blendSha256"]
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    bpy.context.preferences.filepaths.save_version=0
    base=bpy.data.objects[pocket.HOST]
    fitted=list(bpy.context.scene.objects)
    assert {o.name for o in fitted}=={pocket.HOST,*prior["components"]}
    parts=[rack(),board("B-Board-Tall",LARGE,35.2,69.8,2.75,TAN),
           board("B-Board-Short",SMALL,29.5,54.7,2.2,SAGE),guides(),keeper()]
    modeled=[pocket.emit(p) for p in parts]
    checked={}
    for o in modeled:
        vertices,faces=geometry(o)
        checked[o.name]={"boundsShipCm":[vertices.min(0).round(4).tolist(),vertices.max(0).round(4).tolist()],"triangles":len(faces)}
    bores={}
    for o,origin,h in ((modeled[1],LARGE,69.8),(modeled[2],SMALL,54.7)):
        v,tri=geometry(o)
        tree=BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True)
        checks=[]
        for u,expected in ((5.6,False),(4.1,False),(7.1,False),(2.3,True),(8.9,True)):
            position=along(origin,u,4.,FLOOR+1.24+h-6.4)
            actual=tree.ray_cast(position,(-BOARD_NORMAL[0],-BOARD_NORMAL[1],0.),9.)[0] is not None
            assert actual==expected,(o.name,u,actual)
            checks.append(actual)
        bores[o.name]=checks
    edit=OUT/"K01-Galley-Board-Rack-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(edit))
    bpy.ops.object.select_all(action="DESELECT")
    # Join the fitted submeshes first, so their section/slot order is inherited.
    for group in (fitted,modeled):
        for o in group:o.select_set(True)
        base.select_set(True)
        bpy.context.view_layer.objects.active=base
        bpy.ops.object.join()
    geo.OUT=OUT
    row=export([base])[pocket.HOST]
    old=prior["assets"][pocket.HOST]
    assert row["triangles"]==old["triangles"]+sum(r["triangles"] for r in checked.values())
    assert row["slots"][:len(old["slots"])]==old["slots"]
    row.update(sourceTriangles=old["sourceTriangles"],sourceSlots=old["sourceSlots"],
               sha256=digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx")))
    fit={"openingWidthCm":39.08,"apertureFrontYcm":FRONT,"doorFaceNearestYcm":-197.62,
         "keeperFrontYcm":FRONT+1.39,"fixedCarcassLeftXcm":-147.50,
         "rackRightXcm":RIGHT,"worktopUndersideCm":106.12,
         "mountShoeTopCm":106.15,"holesDiameterCm":4.96,
         "boardsWidthHeightThicknessCm":[[35.2,69.8,2.75],[29.5,54.7,2.2]],
         "doorHingeNominalXcm":-136+1.92,"staticDisplay":True,
         "inheritedFBX":old["sha256"],"inheritedTriangles":old["triangles"],
         "boreHitChecks_center_innerL_innerR_outerL_outerR":bores}
    result=dict(design="B - upright cutting boards in port counter return",blendSha256=digest(edit),
                baselineAsset=prior["baselineAsset"],assets={pocket.HOST:row},
                components={**prior["components"],**checked},assemblyFit=fit,installed=False,
                addedLights=0,editableCoordinates=prior["editableCoordinates"])
    (OUT/"geometry.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print("K01 CUTTING BOARD SLOT",row["triangles"],row["slots"],row["sha256"],flush=True)


if __name__=="__main__":
    main()
