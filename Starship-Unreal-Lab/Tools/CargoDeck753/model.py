"""Form the existing K-01 tread and machine two removable covers in ship centimetres."""
import importlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[2]
RIBS_R2 = "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:] == ["ribs-r2"]
OUT = LAB / "Automation/Evidence/K01CargoDeckStudy" / ("ribs-r2" if RIBS_R2 else "sample")
FBX = OUT / "fbx"
FBX.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
sys.path.insert(0, str(Path(bpy.utils.resource_path("LOCAL")) / "scripts/addons_core/io_scene_fbx"))
import fbx2json

source = {r["id"]: r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
objects = {}
mats = {}
palette = {"0080":(.208,.267,.306), "0235":(.07,.09,.10), "0233":(.14,.18,.19),
           "0073":(.19,.21,.23), "0032":(.51,.55,.57), "0000":(.035,.043,.045)}
for suffix,rgb in palette.items():
    m = bpy.data.materials.new("mat_"+suffix)
    m.diffuse_color = (*rgb,1)
    mats[m.name] = m

def new_mesh(name, verts, faces, material):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    o = bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(o)
    m.materials.append(mats[material])
    return o

def rectangle(x,y,hx,hy,r):
    result = []
    for sx,sy,start in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for j in range(5):
            a=math.radians(start+j*22.5)
            result.append((x+sx*(hx-r)+r*math.cos(a), y+sy*(hy-r)+r*math.sin(a)))
    return result

def circle(x,y,r,n=16):
    return [(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n)) for i in range(n)]

def press_loop(x,y,w,h):
    # Ten samples keep broad, rounded ends at the close camera's pixel size.
    return [(x+sx*w,y+sy*h+dy*w) for sx,sy,dy in
            ((1,1,-1),(.707,1,-.293),(0,1,0),(-.707,1,-.293),(-1,1,-1),
             (-1,-1,1),(-.707,-1,.293),(0,-1,0),(.707,-1,.293),(1,-1,1))]

def shell(name, levels, material):
    n = len(levels[0][0])
    assert all(len(poly)==n for poly,z in levels)
    vertices=[(x,y,z) for poly,z in levels for x,y in poly]
    faces=[tuple(reversed(range(n)))]
    for i in range(len(levels)-1):
        for j in range(n):
            a=i*n+j
            b=i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    return new_mesh(name,vertices,faces,material)

def join(parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    if len(parts)>1: bpy.ops.object.join()
    return parts[0]

def boolean(obj, tool, operation="DIFFERENCE"):
    planar_uv(obj)
    planar_uv(tool)
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new(operation, "BOOLEAN")
    mod.solver="EXACT"
    mod.operation=operation
    mod.object=tool
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)
    assert len(obj.data.polygons)>0,obj.name

def planar_uv(obj):
    m=obj.data
    for layer_name, scale in (("UVMap",.02),("SourceProjection",.01)):
        if m.uv_layers.get(layer_name): continue
        uv=m.uv_layers.new(name=layer_name,do_init=False)
        for poly in m.polygons:
            axis=max(range(3),key=lambda k:abs(poly.normal[k]))
            a,b=((1,2),(0,2),(0,1))[axis]
            for li in poly.loop_indices:
                pos=m.vertices[m.loops[li].vertex_index].co
                uv.data[li].uv=(pos[a]*scale,pos[b]*scale)

def continue_tread_uv(host, emboss):
    """Form the parent sheet's top mapping over each emboss, without a texture seam."""
    planar_uv(emboss)
    mesh=host.data
    mesh.calc_loop_triangles()
    # An untouched large top triangle determines the affine projection of the sheet.
    tri=max((t for t in mesh.loop_triangles if t.normal.z>.999 and
             min(mesh.vertices[i].co.z for i in t.vertices)>top_a-.01),key=lambda t:t.area)
    xy=np.array([(*mesh.vertices[i].co[:2],1) for i in tri.vertices])
    for layer in mesh.uv_layers:
        uv=emboss.data.uv_layers.get(layer.name)
        if uv is None: continue
        transform=np.linalg.solve(xy,[list(layer.data[i].uv) for i in tri.loops])
        for face in emboss.data.polygons:
            if face.normal.z<=0: continue
            for li in face.loop_indices:
                pos=emboss.data.vertices[emboss.data.loops[li].vertex_index].co
                uv.data[li].uv=np.array((pos.x,pos.y,1))@transform

# Build stock faces in a right-handed ship frame, with Blender Y opposite to UE.
# Preserve each source corner UV on the surfaces through which we punch the holes.
trees={}
def stock(part):
    row=source[part]
    f=row["fbx"]
    if f not in trees:
        root,_=importlib.reload(fbx2json).parse(str(LAB/"SourceData/FBX"/f),use_namedtuple=True)
        trees[f]=next(n for n in root.elems if n.id==b"Objects").elems
    geo=next(n for n in trees[f] if n.id==b"Geometry" and n.props[1].split(b"\0")[0]==part.encode())
    children={e.id:e for e in geo.elems}
    x0,y0,z0=row["origin"]
    raw=np.array(children[b"Vertices"].props[0]).reshape(-1,3)*100+(x0,-y0,z0)
    faces,face=[],[]
    for k in children[b"PolygonVertexIndex"].props[0]:
        face.append(k if k>=0 else -k-1)
        if k<0:
            faces.append(tuple(face))
            face=[]
    obj=new_mesh(part,raw.tolist(),faces,row["slots"][0])
    for layer in (l for l in geo.elems if l.id==b"LayerElementUV"):
        items={l.id:l.props[0] for l in layer.elems}
        uv=obj.data.uv_layers.new(name=items[b"Name"].decode() or "UVMap",do_init=False)
        coords=np.array(items[b"UV"]).reshape(-1,2)
        indices=items.get(b"UVIndex",range(len(obj.data.loops)))
        assert len(indices)==len(obj.data.loops)
        for i,j in enumerate(indices): uv.data[i].uv=coords[j]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),part
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj

top_a=source["part_02313"]["boundsMax"][2]
top_b=source["part_00755"]["boundsMax"][2]
assert abs(top_a-1.72)<.001 and abs(top_b-1.65)<.001

def aperture(obj,x):
    profile=rectangle(x,0,24,39,1.5)
    boolean(obj,shell("opening",[(profile,-6),(profile,5)],obj.data.materials[0].name))

panels=(("part_02313",-350),) if RIBS_R2 else (("part_00755",-610),("part_02297",-350),("part_02313",-350))
for part,x in panels:
    obj=stock(part)
    aperture(obj,x)
    objects[part]=[obj]

# The tool rolls out at both ends. Each profile is a series of half-widths,
# half-lengths and rises in centimetres, relative to the unpressed face.
if RIBS_R2:
    offsets=(-9,0,9)
    profile=((3.45,13.50,-.065),(3.24,13.25,.06),(2.55,12.56,.256),
             (1.73,11.75,.305),(.80,10.83,.32))
else:
    offsets=(-10,-5,0,5,10)
    profile=((1.42,9.71,-.065),(1.10,9.28,.105),(.67,8.82,.183),(.35,8.5,.20))
presses=[]
for centre in (-533,-476,-419):
    for dx in offsets:
        for y in (-22,22):
            x=centre+dx
            levels=[]
            for width,length,rise in profile:
                levels.append((press_loop(x,y,width,length),top_a+rise))
            presses.append(shell("press",levels,"mat_0235"))
tread=objects["part_02313"][0]
formed=join(presses)
continue_tread_uv(tread,formed)
boolean(tread,formed,"UNION")
assert abs(max(v.co.z for v in tread.data.vertices)-top_a-profile[-1][2])<.003

def pin(x1,y1,x2,y2,z,r,name,mat):
    # U-shaped pull sections and hinges are physical round stock, with closed ends.
    return sweep([(x1,y1),(x2,y2)],z,r,name,mat)

def sweep(points,z,r,name,mat):
    vertices=[]
    n=10
    for i,(x,y) in enumerate(points):
        ax,ay=points[max(i-1,0)]
        bx,by=points[min(i+1,len(points)-1)]
        norm=math.hypot(bx-ax,by-ay)
        for j in range(n):
            a=j*math.tau/n
            vertices.append((x-(by-ay)/norm*r*math.cos(a),y+(bx-ax)/norm*r*math.cos(a),z+r*math.sin(a)))
    faces=[tuple(reversed(range(n)))]
    for i in range(len(points)-1):
        for j in range(n):
            a=i*n+j
            b=i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    return new_mesh(name,vertices,faces,mat)

cover_positions=() if RIBS_R2 else ((1942,-350,top_a),(1947,-610,top_b))
for p,x,z in cover_positions:
    name=f"part_{p:05d}"
    base="mat_0080"
    def plate(dx,dy,r):return rectangle(x,0,dx,dy,r)
    lid=shell("removable sheet",[(plate(23.55,38.55,1.20),z-.60),
                (plate(23.55,38.55,1.20),z-.12),(plate(23.43,38.43,1.13),z)],base)
    outer=plate(23.98,38.98,1.49)
    inner=plate(22.6,37.6,1.05)
    seal=shell("rebated seat",[(outer,z-.98),(outer,z-.46)],"mat_0000")
    boolean(seal,shell("inner",[(inner,z-1.5),(inner,z)],"mat_0000"))
    parts=[lid,seal]
    for i in range(1,5):
        fastener=f"part_{p+i:05d}"
        bx,ue_y,_=source[fastener]["origin"]
        by=-ue_y
        boolean(lid,shell("countersink",[(circle(bx,by,.68),z-1.2),(circle(bx,by,.68),z-.47),
                    (circle(bx,by,1.12),z-.02),(circle(bx,by,1.15),z+.3)],base))
        head=shell("countersunk head",[(circle(bx,by,.65),z-.52),(circle(bx,by,1.06),z-.11),
                    (circle(bx,by,.98),z-.065)],"mat_0032")
        boolean(head,shell("hex key",[(circle(bx,by,.40,6),z-.34),(circle(bx,by,.40,6),z+.15)],"mat_0032"))
        objects[fastener]=[head]
    hx=x+16.5
    mouth=rectangle(hx,0,3.0,8.55,1.45)
    narrow=rectangle(hx,0,2.67,8.22,1.22)
    boolean(lid,shell("folding pull cutout",[(narrow,z-1.1),(narrow,z-.22),(mouth,z),(mouth,z+.50)],base))
    well=shell("pressed well",[(rectangle(hx,0,3.00,8.50,1.45),z-2.12),
                               (rectangle(hx,0,3.00,8.50,1.45),z-.48)],"mat_0080")
    boolean(well,shell("well cavity",[(rectangle(hx,0,2.30,7.77,1.1),z-1.89),
                (narrow,z-.49),(narrow,z-.2)],base))
    parts.append(well)
    handle=[(hx-1.24,-6.45),(hx+.62,-6.45),(hx+1.21,-6.22),(hx+1.44,-5.62),
            (hx+1.44,5.62),(hx+1.21,6.22),(hx+.62,6.45),(hx-1.24,6.45)]
    parts.append(sweep(handle,z-.60,.47,"folded pull","mat_0032"))
    for y in (-6.45,6.45):
        parts.append(pin(hx-1.24,y-.80,hx-1.24,y+.80,z-.59,.52,"hinge","mat_0080"))
    objects[name]=parts

spec={}
for part,pieces in objects.items():
    for o in pieces: planar_uv(o)
    obj=join(pieces)
    obj.name=part
    obj.data.calc_loop_triangles()
    points=np.asarray([list(v.co) for v in obj.data.vertices])
    tris=np.asarray([tuple(t.vertices) for t in obj.data.loop_triangles],dtype=np.int32)
    slots=[mat.name for mat in obj.data.materials]
    indices=np.asarray([t.material_index for t in obj.data.loop_triangles])
    np.savez_compressed(OUT/(part+".npz"),pts=points,faces=tris,slots=np.array(slots),indices=indices)
    row=source[part]
    mesh_name=Path(row["fbx"]).stem+"_"+part
    ox,oy,oz=row["origin"]
    local=(points-np.array((ox,-oy,oz)))*np.array((1,-1,1))
    spec[part]=dict(asset="/Game/Wayfarer/Meshes/"+mesh_name,triangles=len(tris),slots=slots,
                    bySlot={s:int(np.sum(indices==i)) for i,s in enumerate(slots)},
                    bounds=[local.min(axis=0).round(4).tolist(),local.max(axis=0).round(4).tolist()],
                    sourceTriangles=row["triangles"],pivot=row["origin"])
    objects[part]=obj
assert len(spec)==(1 if RIBS_R2 else 13)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-CargoDeck.blend"))
for part,obj in objects.items():
    x,y,z=source[part]["origin"]
    for v in obj.data.vertices:
        a,b,c=v.co
        v.co=((a-x)/100,(b+y)/100,(c-z)/100)
    join([obj])
    dest=FBX/(Path(spec[part]["asset"]).name+".fbx")
    bpy.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={"MESH"},
        axis_forward="-Y",axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
        bake_space_transform=False,mesh_smooth_type="OFF",bake_anim=False)
report=dict(assets=spec,ribGroups=3,ribsPerGroup=2*len(offsets),
            crownCm=profile[-1][2],flushTopShipCm=[top_a,top_b],pullDepthCm=1.89)
if RIBS_R2:
    report.update(centresX=[-533,-476,-419],centresY=[-22,22],offsetsX=offsets,
                  profileHalfWidthHalfLengthRiseCm=profile,retainedCoversFrom="sample/bundle/files.json")
(OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(f"Completed {len(spec)} deck assets with {6*len(offsets)} formed ribs")
