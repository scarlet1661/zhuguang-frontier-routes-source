"""Refine the B seat from its actual saved authoring meshes. Reuse its eye, envelope, and materials."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from detail_parts import pressed_frame,upholstery
from sections import rounded_block

LAB=Path(__file__).resolve().parents[2]
BASE=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b"
OUT=BASE.parent/"open-frame-b2"
(OUT/"fbx").mkdir(parents=True,exist_ok=True)
spec=json.loads((BASE/"geometry.json").read_bytes())
opening=BASE/"K01-PilotSeat-B.blend"
bpy.ops.wm.open_mainfile(filepath=str(opening))
bpy.context.preferences.filepaths.save_version=0
sourced={}
for part,row in spec["assets"].items():
    obj=bpy.data.objects[part]
    m=obj.data
    m.calc_loop_triangles()
    assert len(m.loop_triangles)==row["triangles"] and list(obj.matrix_world.to_translation())==[0,0,0]
    linked=[[] for _ in m.vertices]
    for edge in m.edges:
        a,b=edge.vertices
        linked[a].append(b)
        linked[b].append(a)
    points=np.array([list(v.co) for v in m.vertices])*(1,-1,1)
    islands=[]
    seen=set()
    for index in range(len(points)):
        if index in seen:continue
        todo=[index]
        found=[]
        seen.add(index)
        while todo:
            start=todo.pop()
            found.append(start)
            for other in linked[start]:
                if other not in seen:
                    todo.append(other)
                    seen.add(other)
        islands.append(points[found])
    sourced[part]=islands


def only(items,predicate):
    matching=[p for p in items if predicate(p)]
    assert len(matching)==1,len(matching)
    return matching[0]


def stations(pts,shape):
    layers=np.round(pts[:,2],3)
    result=[]
    for z in np.unique(layers):
        ring=pts[layers==z]
        low=ring.min(0)
        high=ring.max(0)
        if shape=="pad":
            result.append((z,(high[1]-low[1])/2,low[0],high[0]))
        else:
            result.append((z,(high[0]+low[0])/2,(high[1]+low[1])/2,(high[0]-low[0])/2,(high[1]-low[1])/2))
    return np.asarray(result)


old_shell=sourced["part_00064"]
back=stations(only(old_shell,lambda p:np.ptp(p[:,1])>58 and np.ptp(p[:,2])>80),"pad")
head=stations(only(old_shell,lambda p:np.ptp(p[:,1])>44 and p[:,2].min()>152),"pad")
rail=stations(only(sourced["part_00069"],lambda p:np.ptp(p[:,2])>95 and p[:,1].min()>20),"rail")
assert len(back)==15 and len(head)==10 and len(rail)==14
assert np.isclose(back[0,0],70.) and abs(head[-1,0]-181.9)<.001
mats={m:bpy.data.materials[m] for m in ("mat_0005","mat_0007","mat_0002","mat_0009")}
for part in spec["assets"]:
    bpy.data.objects.remove(bpy.data.objects[part],do_unlink=True)
soft=[upholstery("Fitted back cover",back,mats["mat_0005"]),
      upholstery("Fitted head cover",head,mats["mat_0005"],True),
      rounded_block("Original label bedding",(682.68,-14.,115.1),(685.2,14.,124.9),mats["mat_0005"],.85)]
hard=pressed_frame(rail,mats["mat_0002"],mats["mat_0007"],mats["mat_0009"])
inspection=[]
for piece in [*soft,*hard]:
    m=bmesh.new()
    m.from_mesh(piece.data)
    bad=sum(not e.is_manifold for e in m.edges)
    volume=abs(m.calc_volume(signed=True))
    m.free()
    assert bad==0 and volume>.004,(piece.name,bad,volume)
    group=piece.vertex_groups.new(name=piece.name)
    group.add(list(range(len(piece.data.vertices))),1.0,"REPLACE")
    inspection.append(dict(piece=piece.name,boundaryOrNonmanifoldEdges=bad,volumeCm3=round(volume,3)))

for part,pieces in (("part_00064",soft),("part_00069",hard)):
    row=spec["assets"][part]
    old_count=row["triangles"]
    obj=next(p for p in pieces if p.data.materials[0].name==row["slots"][0])
    bpy.ops.object.select_all(action="DESELECT")
    for p in pieces:p.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.join()
    obj.name=part
    obj.data.name=part+"_B2"
    mesh=obj.data
    mesh.calc_loop_triangles()
    assert all(t.area>1.e-8 for t in mesh.loop_triangles),part
    xyz=np.array([list(v.co) for v in mesh.vertices])*(1,-1,1)
    local=xyz-np.asarray(row["pivot"])
    slots=[m.name for m in mesh.materials]
    assert set(slots)==set(row["slots"]) and slots[0]==row["slots"][0],(part,slots)
    assert len(mesh.uv_layers)==row["uvChannels"]==2
    row.update(previousCandidateTriangles=old_count,triangles=len(mesh.loop_triangles),slots=slots,
               bounds=[local.min(0).tolist(),local.max(0).tolist()])
    # The original fixed armrests begin at |Y|38 from X690 onward, and the pilot faces +X.
    in_arm_x=xyz[(xyz[:,0]>=690.) & (xyz[:,2]>=76.5) & (xyz[:,2]<=91.5)]
    assert not len(in_arm_x) or np.abs(in_arm_x[:,1]).max()<38
    assert xyz[:,0].max()<725 and xyz[:,2].max()<=181.905
    assert np.abs(xyz[:,1]).max()<=39.0,(part,np.abs(xyz[:,1]).max())
spec["sourceBlendSHA256"]=hashlib.sha256(opening.read_bytes()).hexdigest()
spec["revision"]="Open frame B2"
spec["details"]=dict(channelDepthCm=1.61,lowerTangFaceClearanceCm=[.45,.48],shoulderFaceClearanceCm=.43,
                     backCoverSeamDepthCm=.75,headCoverSeamDepthCm=.60,sameWeaveAs="open-frame-b")
(OUT/"geometry.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
(OUT/"formed-parts.json").write_text(json.dumps(inspection,indent=2),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-PilotSeat-B2.blend"))
for part,row in spec["assets"].items():
    obj=bpy.data.objects[part]
    origin=np.asarray(row["pivot"])*(1,-1,1)
    for v in obj.data.vertices:v.co=(np.asarray(v.co)-origin)/100
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(row["asset"]).name+".fbx")),use_selection=True,
                             object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
print("B2",[(p,v["previousCandidateTriangles"],v["triangles"]) for p,v in spec["assets"].items()],flush=True)
