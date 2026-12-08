"""K-01 pilot seat B. Build only the rear upholstery and its two pressed side members."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from sections import mesh_object, ring_rect, rod, rounded_block

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b"
FBX=OUT/"fbx"
FBX.mkdir(parents=True,exist_ok=True)
manifest=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())
rows={r["id"]:r for r in manifest["parts"]}
label=next(r for r in manifest["labels"] if r["id"]=="text_part_01177")
assert abs(label["boundsMin"][0]-682.5)<.01
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
colors={"mat_0005":(.105,.132,.142),"mat_0007":(.091,.118,.124),"mat_0002":(.44,.48,.47),"mat_0009":(.28,.31,.32)}
materials={}
for key,rgb in colors.items():
    m=bpy.data.materials.new(key)
    m.diffuse_color=(*rgb,1)
    materials[key]=m
fabric=materials["mat_0005"]
frame=materials["mat_0002"]
joint=materials["mat_0007"]
metal=materials["mat_0009"]

# Stations are bottom, width, back and front. The underlying front pads start at X707.5.
body_profile=[
    (70.0,25.0,691.0,702.8),(70.7,28.2,688.2,705.8),(72.4,30.6,685.7,708.4),
    (76.0,31.8,684.0,709.0),(84.,32.4,683.7,708.9),(104.,33.4,683.5,708.8),
    (116.,33.6,683.05,708.8),(124.,33.6,683.06,708.8),(132.,33.4,683.15,708.7),
    (137.,32.0,683.4,708.6),(145.,29.0,684.1,708.5),(149.5,27.5,685.0,708.0),
    (153.,25.6,686.0,707.4),(155.2,23.4,687.9,705.6),(156.,19.5,691.4,703.2)]
head_profile=[
    (152.9,18.4,688.2,697.8),(153.4,21.7,685.1,699.7),(155.1,23.8,682.9,701.7),
    (158.,24.6,681.7,702.7),(164.,24.5,680.9,703.0),(173.9,23.2,680.7,702.1),
    (177.2,22.7,680.9,701.9),(179.4,21.4,681.7,701.5),(181.1,19.6,683.0,700.7),
    (181.9,17.0,686.0,698.3)]
def pad_point(station,a):
    z,w,back,front=station
    c,s=math.cos(a),math.sin(a)
    return ((back+front)/2+(front-back)/2*math.copysign(abs(c)**.60,c),
            w*math.copysign(abs(s)**.66,s),z)
def pad(name,stations):
    angles=np.linspace(0,math.tau,48,endpoint=False)
    return mesh_object(name,[[pad_point(row,t) for t in angles] for row in stations],fabric,True)
upholstery=[pad("One-piece back cushion",body_profile),pad("Head cushion",head_profile)]
# A sewn welt jogs through the shoulder taper and follows the rear quarter of each cover.
for key,profile,r in (("back",body_profile,.31),("head",head_profile,.26)):
    for side in (-1,1):
        points=[]
        for row in profile[1:-1]:
            x,y,z=pad_point(row,side*2.42)
            points.append((x-.14,y+side*.10,z))
        upholstery.append(rod(f"{key} bound seam {side}",points,r,fabric,sides=8))
# The existing label face is at X682.5. This small backing beds into the upholstery.
upholstery.append(rounded_block("Label bedding",(682.68,-14.0,115.1),(685.2,14.0,124.9),fabric,.85))

# The flanged shoulder changes width with the cover. Its pivot heads sit on the broad rear face.
profile=[
    (55.4,682.8,32.5,1.9,1.8),(56.2,682.8,32.5,2.45,2.5),
    (63.6,683.0,33.2,2.6,3.0),(70.5,683.6,34.7,2.65,3.0),
    (79.5,683.9,35.6,2.7,2.9),(113.,683.9,36.0,2.65,2.8),
    (123.,684.,35.8,2.65,2.8),(129.8,684.,35.1,2.65,2.8),
    (134.5,683.9,33.6,2.65,2.8),(141.8,683.6,30.6,2.55,2.85),
    (148.4,683.45,27.45,2.52,2.95),(151.4,683.45,26.65,2.50,2.8),
    (153.1,683.6,26.4,2.36,2.25),(154.3,683.8,26.3,1.88,1.23)]
frame_parts=[]
for side in (-1,1):
    bands=[]
    for z,x,y,hx,hy in profile:
        # Wide softened outer web and a rolled return along the seat side.
        bands.append([(v,w,z) for v,w in ring_rect(x,side*y,hx,hy,.74,3)])
    frame_parts.append(mesh_object(f"Pressed side rail {side}",bands,frame,True))
    # A short spacer at the top makes the through pin meet the cushion carrier.
    frame_parts.append(rounded_block(f"Shoulder lugs {side}",(684.2,side*26.9-2.8,146.0),(694,side*26.9+2.8,151.8),joint,1.15))
    frame_parts.append(rounded_block(f"Lower clevis {side}",(680.75,side*32.6-3.4,55.4),(693.0,side*32.6+3.4,70.1),joint,1.15))
    # One bolt per structural joint, with an actual inset hexagonal socket.
    for z,y,x,rad in ((149.1,27.05,680.98,1.72),(63.6,32.65,680.75,1.85)):
        ring=[]
        for ax,rad_here in ((x+.37,rad*.89),(x+.06,rad),(x-.29,rad*.94),(x-.46,rad*.78),(x-.46,rad*.42),(x-.16,rad*.38)):
            ring.append([(ax,side*y+rad_here*math.cos(a),z+rad_here*math.sin(a)) for a in np.linspace(0,math.tau,12,endpoint=False)])
        frame_parts.append(mesh_object(f"Recessed pin {side} {z}",ring,metal,False,False))
        hexes=[]
        for ax,r in ((x-.14,rad*.40),(x+.14,rad*.36)):
            hexes.append([(ax,side*y+r*math.cos(a),z+r*math.sin(a)) for a in np.linspace(0,math.tau,6,endpoint=False)])
        frame_parts.append(mesh_object(f"Tool socket {side} {z}",hexes,joint))
    frame_parts.append(rounded_block(f"Pan foot {side}",(685.5,side*29.8-3.0,55.8),(707.4,side*29.8+3.0,61.0),joint,1.05))
# Crossmember runs behind the cushions and lands on the original pan through both feet.
frame_parts.append(rounded_block("Crossmember",(683.,-34.1,58.1),(692.8,34.1,64.45),frame,1.35))

assets={}
def assemble(ident,items,first,binding=None):
    first_obj=next(o for o in items if o.data.materials[0].name==first)
    bpy.ops.object.select_all(action="DESELECT")
    for o in items:o.select_set(True)
    bpy.context.view_layer.objects.active=first_obj
    bpy.ops.object.join()
    o=bpy.context.object
    o.name=ident
    o.data.name=ident
    o.data.calc_loop_triangles()
    assert all(t.area>1.e-8 for t in o.data.loop_triangles),ident
    row=rows[ident]
    points=np.array([tuple(v.co) for v in o.data.vertices])*(1,-1,1)
    local=points-np.asarray(row["origin"])
    asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+ident
    slots=[m.name for m in o.data.materials]
    assert len(slots)==len(set(slots)) and slots[0]==row["slots"][0]
    assets[ident]=dict(asset=asset,sourceTriangles=row["triangles"],triangles=len(o.data.loop_triangles),slots=slots,
                       uvChannels=len(o.data.uv_layers),pivot=row["origin"],bounds=[local.min(0).tolist(),local.max(0).tolist()],
                       bindings=binding or {})
    return o
shell=assemble("part_00064",upholstery,"mat_0005",{"mat_0005":"/Game/Wayfarer/PilotSeat756/M_K01_SeatWeave"})
spine=assemble("part_00069",frame_parts,"mat_0007")
spec={"assets":assets,"source":"SourceData/import-manifest.json","seatLabel":label["sourcePath"],
      "lowerCrossmemberTopZ":64.45,"backCushionBottomZ":70.0,"clearOpeningCm":5.55,
      "headTopZ":181.9,"seatEyeUE":[725,0,187],"armrests":["part_00070","part_00072"],
      "stockContext":["part_00062","part_00063","part_00065","part_00066","part_00067","part_00068",
                      "part_00070","part_00071","part_00072","part_00073","part_00074","part_01172","part_01173",
                      "part_01174","part_01175","part_01181","part_01185"]}
(OUT/"geometry.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-PilotSeat-B.blend"))
for o in (shell,spine):
    g=assets[o.name]
    pivot=np.array(g["pivot"])*(1,-1,1)
    for v in o.data.vertices:v.co=(np.asarray(v.co)-pivot)/100
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.fbx(filepath=str(FBX/(Path(g["asset"]).name+".fbx")),use_selection=True,object_types={"MESH"},
                             axis_forward="-Y",axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
                             mesh_smooth_type="OFF",bake_anim=False)
print("Authored",[(k,v["triangles"]) for k,v in assets.items()],flush=True)
