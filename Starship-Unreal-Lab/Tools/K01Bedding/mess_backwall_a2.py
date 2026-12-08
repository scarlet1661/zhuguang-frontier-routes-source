"""A2/B mess wall. Author at ship centimetres; keep the existing display actor and its face."""
from pathlib import Path
from math import cos, sin, radians, tau
import json
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo
from galley_dining_meal_b import path_tube
from mess_wall_flask import build_objects

OUT = geo.STUDY / "galley-dining-b/mess-backwall-a2/model"
LEAF, FRAME, WALL, GRIP = "part_00196", "part_00195", "part_00197", "part_01376"
PAINT, EDGE, STEEL, DARK, PAPER = "mat_0019", "mat_0017", "mat_0002", "mat_0000", "mat_0130"
PHOTOS = [("K01_Print02", 166.75, 117.65, 292.75, 1.6),
          ("K01_Print03", 140.10, 115.95, 293.00, 3.4)]
PRINT_W, PRINT_H, BORDER = 31.2, 21.4, .72


def profile(bounds, radius, y):
    return geo.plane(geo.ring(*bounds, radius, n=5), y)


def inset(b, d):
    x0,x1,z0,z1=b
    return x0+d,x1-d,z0+d,z1-d


def front_panel(p,b,y,back,r,mat,edge=.20):
    # y grows towards the wall. Fold the skin back, keeping a small edge highlight.
    p.loft([profile(inset(b,edge),max(.05,r-edge),y),
            profile(inset(b,.25*edge),max(.05,r-.25*edge),y+.25*edge),
            profile(b,r,y+edge),profile(b,r,back)],mat,False,True)


def pierced(p,b,r,opening,ro,y,back,mat,inside):
    p.loft([profile(b,r,y+.22),profile(inset(b,.15),r-.15,y),
            profile(opening,ro,y),profile(inset(opening,.20),ro-.20,y+.20),
            profile(inset(opening,.20),ro-.20,back),profile(b,r,back)],mat,
           materials=[mat,mat,mat,inside,inside,inside])


def make_door():
    # Cabinet position is original. Place a stamped and genuinely open finger pull
    # on its opening edge, clear of the console and its upper auxiliary display.
    face=(288.95,356.31,84.75,162.22)
    cup=(296.8,304.2,115.4,135.0)
    door=geo.Part(LEAF)
    pierced(door,face,2.3,cup,2.5,285.60,287.0,PAINT,"mat_0001")
    handle=geo.Part(GRIP)
    rings=[(inset(cup,-.32),2.70,285.59),(inset(cup,-.22),2.62,285.40),
           (inset(cup,.18),2.32,285.40),(inset(cup,.48),2.02,285.74),
           (inset(cup,.72),1.78,286.29),(inset(cup,.89),1.61,288.65),
           (inset(cup,1.09),1.38,288.95)]
    profiles=[profile(b,r,y) for b,r,y in rings]
    handle.loft(profiles,STEEL,False,False,[STEEL,STEEL,STEEL,"mat_0233",DARK,DARK])
    # Join the cup to a concealed exterior wall in order to preserve front-face
    # normals for the inside surface during Blender's closed-volume normal pass.
    a=handle.loop(profiles[-1]);handle.face(a,DARK)
    handle.loft([profiles[0],profile(inset(cup,-.32),2.70,289.30)],"mat_0233",False,False)
    handle.face(handle.loop(profile(inset(cup,-.32),2.70,289.30)),"mat_0233")
    frame=geo.Part(FRAME)
    casing=(287.90,359.5,84.05,162.85)
    pierced(frame,casing,1.12,inset(face,-.40),2.70,285.87,291.8,PAINT,DARK)
    # The dark return is visible through the narrow working clearance of the leaf.
    frame.loft([profile(inset(face,-.37),2.67,289.20),
                profile(inset(face,.56),1.74,289.20),profile(inset(face,.56),1.74,290.2),
                profile(inset(face,-.37),2.67,290.2)],DARK)
    front_panel(frame,(287.90,359.5,163.08,241.2),286.0,301.,1.1,PAINT)
    front_panel(frame,(287.90,359.5,65.0,83.84),286.0,301.,.9,PAINT)
    return frame.object(),door.object(),handle.object()


def paper_points(x,z,ang,y,w,h):
    a=radians(ang)
    return [(x+u*cos(a)-v*sin(a),y,z+u*sin(a)+v*cos(a))
            for u,v in ((w/2,h/2),(-w/2,h/2),(-w/2,-h/2),(w/2,-h/2))]


def photographs(p):
    for ink,x,z,y,ang in PHOTOS:
        edge=paper_points(x,z,ang,y,PRINT_W,PRINT_H)
        back=paper_points(x,z,ang,y+.105,PRINT_W,PRINT_H)
        printed=paper_points(x,z,ang,y,PRINT_W-2*BORDER,PRINT_H-2*BORDER)
        # Shared vertices form an outward-facing closed paper body. The image
        # is the front of the sheet itself and never z-fights its cream border.
        e,b,q=(p.loop(pts) for pts in (edge,back,printed))
        for i in range(4):
            j=(i+1)%4
            p.face([q[i],q[j],e[j],e[i]],PAPER)
            p.face([e[i],e[j],b[j],b[i]],PAPER)
        p.face(b,PAPER);p.face(q,ink)
    # One wall-mounted clip clamps both overlapped postcard edges.
    cx,cz=153.0,128.8
    front_panel(p,(cx-12.25,cx+12.25,cz-.10,cz+3.15),292.98,293.43,.68,STEEL,.10)
    for xx in (cx-10.6,cx+10.6):
        path_tube(p,[(xx,293.04,cz+1.52),(xx,292.70,cz+1.52)],.55,EDGE,16)
        p.box(xx-.33,xx+.33,292.658,292.708,cz+1.46,cz+1.57,DARK)
    cross=[(293.05,cz+1.90),(292.75,cz+2.05),(291.70,cz+.92),
           (291.50,cz+.28),(291.83,cz-2.55),(292.05,cz-2.72),
           (292.62,cz-2.72),(292.79,cz-2.54),(292.23,cz+.08),(292.22,cz+.63)]
    p.loft([[(cx+dx,y,z) for y,z in cross] for dx in (-5.65,5.65)],STEEL,False,True)
    for dx in (-3.6,3.6):
        front_panel(p,(cx+dx-.36,cx+dx+.36,cz+.4,cz+3.0),291.95,293.1,.30,EDGE,.09)
    path_tube(p,[(cx-4.25,292.14,cz+2.02),(cx+4.25,292.14,cz+2.02)],.38,STEEL,16)
    coil=[]
    for i in range(91):
        t=i/90
        coil.append((cx-2.4+4.8*t,292.14+.65*cos(t*tau*6),cz+2.02+.65*sin(t*tau*6)))
    path_tube(p,coil,.19,STEEL,9)


def make_wall():
    p=geo.Part(WALL)
    # Stock cargo glass sits slightly tilted inside its bezel. Keep an actual
    # clearance aperture around that whole assembly, including its upper hood.
    b=(111.90,287.81,84.08,162.90)
    open_b=(196.5,286.2,96.65,152.1)
    pierced(p,b,.94,open_b,3.3,293.40,301.80,PAINT,EDGE)
    front_panel(p,(111.90,287.81,163.15,238.7),293.40,310.25,.9,PAINT)
    front_panel(p,(111.90,287.81,15.5,83.82),293.40,309.55,.9,PAINT)
    # Center frame rim is shallow. The turned flange behind it meets the old
    # monitor frame; all original glass, electronics and interaction pieces stay.
    surround=[(inset(open_b,-1.46),4.42,293.42),(inset(open_b,-1.42),4.38,292.92),
              (inset(open_b,-1.14),4.11,292.62),(inset(open_b,-.38),3.51,292.62),
              (inset(open_b,-.05),3.28,292.84),(inset(open_b,.18),3.06,293.28),
              (inset(open_b,.34),2.9,295.82),(inset(open_b,.82),2.43,295.82),
              (inset(open_b,.82),2.43,296.35),(inset(open_b,-1.4),4.36,296.35)]
    p.loft([profile(o,r,y) for o,r,y in surround],PAINT,
           materials=[PAINT,PAINT,PAINT,PAINT,PAINT,PAINT,EDGE,EDGE,EDGE,EDGE])
    photographs(p)
    obj=p.object()
    for name,x,z,y,angle in PHOTOS:
        faces=[f for f in obj.data.polygons if obj.data.materials[f.material_index].name==name]
        assert len(faces)==1 and faces[0].normal.y>.999,(name,[tuple(f.normal) for f in faces])
        a=radians(angle)
        for i in faces[0].loop_indices:
            v=obj.data.vertices[obj.data.loops[i].vertex_index].co
            dx,dz=v.x-x,v.z-z
            uv=(.5-(cos(a)*dx+sin(a)*dz)/(PRINT_W-2*BORDER),
                .5+(-sin(a)*dx+cos(a)*dz)/(PRINT_H-2*BORDER))
            assert all(-.00002 <= n <= 1.00002 for n in uv)
            obj.data.uv_layers[0].data[i].uv=uv
    return obj


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    cabinet_baseline=geo.LAB/"Automation/Evidence/K01CabinLockers760"
    cabinet_reopen=json.loads((cabinet_baseline/"native-reopen.json").read_bytes())
    cabinet_ready=json.loads((cabinet_baseline/"native-ready.json").read_bytes())
    for id in (LEAF,GRIP):
        current=cabinet_reopen[id]
        row=geo.rows[id]
        row["slots"]=[slot for slot,path in current["materials"]]
        row["triangles"]=sum(current["lods"][0]["counts"])
    frame,door,handle=make_door()
    wall=make_wall()
    flask=build_objects()
    for obj in flask:
        for layer,base in zip(obj.data.uv_layers,wall.data.uv_layers,strict=True):
            layer.name=base.name
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [wall,*flask]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=wall
    bpy.ops.object.join()
    blend=OUT/"K01-Mess-A2-02-03.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    geo.OUT=OUT
    rows=geo.export([frame,door,handle,wall])
    for row in rows.values():
        row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    for id in (LEAF,GRIP):
        key=rows[id]["asset"].replace("/Game/","Content/")+".uasset"
        rows[id]["sourceUassetSha256"]=cabinet_ready[key]
    rows[WALL]["bindings"]={ink:"/Game/Wayfarer/K01MessA2/M_"+ink for ink,*_ in PHOTOS}
    info=dict(design="A2 flush service locker and folded cargo screen surround, B shared clip and flask",assets=rows,
              photoMount=dict(printOrder=["02","03"],photoCentersShipCm=[[r[1],r[3],r[2]] for r in PHOTOS],
                             imageUV="u rises toward ship -x; Blender v rises toward +z",stockBladesBuriedCm=round(294.6-293.4,2)),
              cargoMonitorOriginalParts=list(range(183,193)),editableScene=blend.name,
              blendSha256=geo.digest(blend),desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(info,indent=2),encoding="utf-8")
    print("Mess wall assets",[(k,r["triangles"]) for k,r in rows.items()],flush=True)


if __name__=="__main__":
    main()
