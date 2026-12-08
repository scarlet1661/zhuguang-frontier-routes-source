"""Fit the approved A lock to the individual stock openings, keeping original panel finishes."""
import json
import math
from pathlib import Path
import shutil
import sys

import bpy
import numpy as np
import bmesh
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from scope import LAB, OUT, BASE, FRONTS, REUSED, ADJUSTED, part
sys.path.insert(0,str(LAB/"Tools/PilotSeat756"))
from sections import ring_rect,solid
sys.path.insert(0,str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
import fbx2json
import importlib

rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
refs=json.loads((BASE/"geometry.json").read_bytes())["assets"]
(OUT/"fbx").mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
with bpy.data.libraries.load(str(BASE/"K01-StarboardLocker-A.blend"),link=False) as (src,dst):
    dst.objects=[part(1213),part(2273)]
templates={ob.name:ob for ob in dst.objects}
for name,ob in templates.items():
    ob.name="Master_"+name

batches={}
def source_face(row, axis):
    file=row["fbx"]
    if file not in batches:
        importlib.reload(fbx2json)
        root,_=fbx2json.parse(str(LAB/"SourceData/FBX"/file),use_namedtuple=True)
        items=next(e for e in root.elems if e.id==b"Objects")
        batches[file]={m.props[1].split(b"\0")[0].decode():m for m in items.elems if m.id==b"Geometry"}
    g=batches[file][row["id"]]
    field=lambda node,key:next(e for e in node.elems if e.id==key).props[0]
    points=np.array(field(g,b"Vertices")).reshape(-1,3)*(100,-100,100)+np.asarray(row["origin"])
    indices=np.array(field(g,b"PolygonVertexIndex"))
    uv=[]
    for layer in [e for e in g.elems if e.id==b"LayerElementUV"][:2]:
        mapping=field(layer,b"MappingInformationType")
        uvset=np.array(field(layer,b"UV")).reshape(-1,2)
        ref=next((np.array(e.props[0]) for e in layer.elems if e.id==b"UVIndex"),None)
        ii=np.where(indices<0,-1-indices,indices) if mapping in (b"ByVertice",b"ByControlPoint") else np.arange(len(indices))
        uv.append(uvset[ii if ref is None else ref[ii]])
    assert len(uv)==2,row["id"]
    lo,hi=points.min(0),points.max(0)
    assert np.max(abs(np.array([lo,hi])-np.array([row["boundsMin"],row["boundsMax"]])))<.04,row["id"]
    which=lo[1] if axis==1 else hi[1]
    corners=np.where(indices<0,-indices-1,indices)
    tris=[]
    start=0
    for stop in np.flatnonzero(indices<0):
        corners_i=corners[start:stop+1]
        face=points[corners_i]
        if np.max(abs(face[:,1]-which))<.008:
            for i in range(1,len(face)-1):
                ix=np.array([0,i,i+1])
                xz=face[ix][:,[0,2]]
                proj=np.column_stack((xz,np.ones(3)))
                if abs(np.linalg.det(proj))>1e-5:
                    tris.append((np.linalg.inv(proj),[ch[start+ix] for ch in uv]))
        start=stop+1
    assert len(tris)>=2,(row["id"],len(tris))
    return tris

def finish(obj,row,axis):
    # First and second UV channels both come from the actual stock door.
    triangles=source_face(row,axis)
    for f in obj.data.polygons:
        points=[obj.data.vertices[obj.data.loops[i].vertex_index].co for i in f.loop_indices]
        xy=np.array([(p.x,p.z,1.) for p in points])
        ctr=xy.mean(0)
        basis,samples=max(triangles,key=lambda tri:np.min(ctr@tri[0]))
        for uv,sample in zip(obj.data.uv_layers,samples):
            for idx,value in zip(f.loop_indices,xy@basis@sample):
                uv.data[idx].uv=tuple(value)

def mt(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)

def local_y(row,axis):
    return row["boundsMin" if axis==1 else "boundsMax"][1]

def fly_copy(template, delta, side):
    # A proper rotation about Z mirrors the installation to port without negative
    # scale, reversed triangle winding or inward-facing normals.
    obj=bpy.data.objects.new("Locker",template.data.copy())
    bpy.context.collection.objects.link(obj)
    for v in obj.data.vertices:
        x,y,z=v.co
        v.co=(delta+side*(x-691),y*side,z)
    return obj

def ring(x,z,w,h,r,y):
    return [(v,y,b) for v,b in ring_rect(x,z,w/2,h/2,r,4)]

def form_panel(spec,row,face,room_depth):
    low=np.array(row["boundsMin"]); high=np.array(row["boundsMax"])
    w,_,h=high-low
    xc,_,zc=(high+low)/2
    sign=spec.inward
    a,b=spec.along,spec.across
    holew,holeh=(12.72*b,16.52*a) if spec.turned else (16.52*a,12.72*b)
    def hole(d):
        return ring(spec.cx,spec.cz,holew,holeh,1.06*min(a,b),face+d*sign)
    def edge(cut,rad_adjust,d):
        return ring(xc,zc,w-cut,h-cut,spec.radius-rad_adjust,face+d*sign)
    fold=min(2.57,room_depth-.20)
    assert fold>1.5
    sections=[hole(0),edge(1.18,.45,0),edge(.46,.21,.13),edge(.11,.06,.40),edge(0,0,.61),
              edge(0,0,fold-.32),edge(.14,.06,fold-.12),edge(.46,.21,fold),
              edge(1.40,.53,fold),edge(1.40,.53,fold-.2),edge(.58,.26,fold-.2),
              edge(.40,.18,fold-.35),edge(.40,.18,.62),edge(.64,.28,.34),edge(1.20,.46,.20),hole(.20)]
    n=len(sections[0]);faces=[]
    for i in range(len(sections)):
        j=(i+1)%len(sections)
        for k in range(n):
            t=(k+1)%n
            faces.append((i*n+k,i*n+t,j*n+t,j*n+k))
    xyz=np.array(sections).reshape(-1,3)*(1,-1,1)
    obj=solid("Folded door with through aperture",xyz,faces,mt(row["slots"][0]))
    finish(obj,row,sign)
    return obj

def hardware(spec,handle,face,depth_factor):
    master=templates[part(1213)]
    obj=bpy.data.objects.new("Recessed paddle",master.data.copy())
    bpy.context.collection.objects.link(obj)
    for v in obj.data.vertices:
        x,y,z=v.co
        along=(x-691)*spec.along
        across=(z-72.5)*spec.across
        u,h=(-across,along) if spec.turned else (along,across)
        d=(-y-170.70)*depth_factor
        v.co=(spec.cx+spec.inward*u,-(face+spec.inward*d),spec.cz+h)
    assert obj.data.materials[0].name=="mat_0009"
    obj.data.materials[0]=mt(handle["slots"][0])
    return obj

assets={}
jobs=[]
fitted=[]
def register(obj,row):
    key=row["id"]
    obj.name=obj.data.name=key
    obj.data.update()
    obj.data.calc_loop_triangles()
    assert min(t.area for t in obj.data.loop_triangles)>1e-7,key
    pts=np.array([tuple(v.co) for v in obj.data.vertices])*(1,-1,1)
    local=pts-np.array(row["origin"])
    slots=[m.name for m in obj.data.materials]
    assert len(slots)==len(set(slots)) and slots[0]==row["slots"][0],(key,slots,row["slots"])
    asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+key
    data=dict(asset=asset,sourceTriangles=row["triangles"],triangles=len(obj.data.loop_triangles),
              slots=slots,uvChannels=len(obj.data.uv_layers),pivot=row["origin"],
              bounds=[local.min(axis=0).tolist(),local.max(axis=0).tolist()])
    assert data["uvChannels"]==2,key
    assets[key]=data
    jobs.append((obj,data))

for door in FRONTS:
    panel,handle,rim=(rows[part(i)] for i in (door.panel,door.handle,door.frame))
    face=local_y(panel,door.inward)
    available=door.inward*(local_y(rim,door.inward)-face)
    depth_factor=min(1.,(available-.23)/2.41)
    assert .74<depth_factor<=1. and available>2.,(door.room,available)
    outside=(14.2*door.across,18*door.along) if door.turned else (18*door.along,14.2*door.across)
    edges=[door.cx-outside[0]/2-panel["boundsMin"][0],panel["boundsMax"][0]-(door.cx+outside[0]/2),
           door.cz-outside[1]/2-panel["boundsMin"][2],panel["boundsMax"][2]-(door.cz+outside[1]/2)]
    assert min(edges)>.35,(door.room,edges)
    if door.panel in (2266,2268,2273,2275):
        panel_obj=fly_copy(templates[part(2273)],door.cx,door.inward)
    else:
        panel_obj=form_panel(door,panel,face,available)
    latch_obj=hardware(door,handle,face,depth_factor)
    register(panel_obj,panel)
    register(latch_obj,handle)
    fitted.append(dict(room=door.room,panel=panel["id"],handle=handle["id"],frame=rim["id"],
                       center=[door.cx,face,door.cz],inwardY=door.inward,latchWidthHeightCm=outside,
                       closestDoorEdgeCm=round(min(edges),3),pocketToOriginalFrameCm=round(available-depth_factor*2.41,3)))
first=OUT/"first-fit"
exact=set(assets)-ADJUSTED if (first/"geometry.json").exists() else REUSED
source_of_exact=first if (first/"geometry.json").exists() else BASE
exact_rows=json.loads((source_of_exact/"geometry.json").read_bytes())["assets"]
# Preserve the exact FBX bytes for the doors outside the adjustment.
for key in exact:
    assets[key]=exact_rows[key]
(OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,fronts=fitted,
    previouslyAccepted=sorted(REUSED),sourceModel=str(BASE/"K01-StarboardLocker-A.blend")),ensure_ascii=False,indent=2),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-CabinetFronts-A.blend"))
for obj,row in jobs:
    path=OUT/"fbx"/(Path(row["asset"]).name+".fbx")
    if obj.name in exact:
        shutil.copy2(source_of_exact/"fbx"/path.name,path)
        continue
    shift=np.array(row["pivot"])*(1,-1,1)
    for v in obj.data.vertices:
        v.co=(np.array(v.co)-shift)/100
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={"MESH"},
        axis_forward="-Y",axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
        mesh_smooth_type="OFF",bake_anim=False)
print("Cabinet fronts:",len(fitted),"/ meshes:",len(assets),flush=True)

