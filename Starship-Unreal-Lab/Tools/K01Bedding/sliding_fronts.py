"""Build the E bypass-door sample on the approved K-01 bunk, in ship centimetres."""
from pathlib import Path
from math import sin, cos, pi
import hashlib
import json
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "underbunk-fronts/sliding-e"
DECK = "part_00146"
LEFT, RIGHT = "part_00151", "part_00149"
LEFT_GRIP, RIGHT_GRIP = "part_01300", "part_01299"
LINER, TRACK = "part_00148", "part_00150"
PAINT, DARK, SATIN, FABRIC = "mat_0018", "mat_0000", "mat_0002", "mat_0023"
MIRROR = np.array((1., -1., 1.))
TRAVEL = 98.
LABEL = "个人柜 01"
rows = {r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def ring(x0, x1, z0, z1, r, n=7):
    corners = [(x1-r,z1-r,0), (x0+r,z1-r,pi/2), (x0+r,z0+r,pi), (x1-r,z0+r,1.5*pi)]
    return [(x+r*cos(a+i*pi/(2*n)),z+r*sin(a+i*pi/(2*n))) for x,z,a in corners for i in range(n+1)]

def plane(loop,y):
    return [(x,y(x,z) if callable(y) else y,z) for x,z in loop]

def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)

class Part:
    def __init__(self,name):
        self.name=name
        self.v,self.f,self.m=[],[],[]

    def loop(self,points):
        indices=list(range(len(self.v),len(self.v)+len(points)))
        self.v.extend(points)
        return indices

    def face(self,corners,mat):
        self.f.append(corners)
        self.m.append(mat)

    def loft(self,profiles,default,closed=True,caps=False,materials=None):
        loops=[self.loop(points) for points in profiles]
        for level in range(len(loops) if closed else len(loops)-1):
            a,b=loops[level],loops[(level+1)%len(loops)]
            for j in range(len(a)):
                k=(j+1)%len(a)
                self.face([a[j],a[k],b[k],b[j]],materials[level] if materials else default)
        if caps:
            self.face(loops[0][::-1],default)
            self.face(loops[-1],default)

    def slab(self,bounds,front,back,r,bevel,mat):
        x0,x1,z0,z1=bounds
        def edge(k,y):
            return plane(ring(x0+k,x1-k,z0+k,z1-k,max(.025,r-k)),y)
        self.loft([edge(bevel,front),edge(.25*bevel,front-.25*bevel),
                   edge(0,front-bevel),edge(0,back+bevel),
                   edge(.25*bevel,back+.25*bevel),edge(bevel,back)],mat,False,True)

    def box(self,x0,x1,y0,y1,z0,z1,mat):
        assert x0<x1 and y0<y1 and z0<z1
        q=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
        self.loft([plane(q,y0),plane(q,y1)],mat,False,True)

    def object(self):
        ids=list(dict.fromkeys([*rows[self.name]["slots"],*self.m]))
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata((np.asarray(self.v)*MIRROR).tolist(),[],self.f)
        for name in ids: mesh.materials.append(material(name))
        for f,mat in zip(mesh.polygons,self.m): f.material_index=ids.index(mat)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        for name in ("UVMap","UV2"):
            uv=mesh.uv_layers.new(name=name)
            for f in mesh.polygons:
                axis=max(range(3),key=lambda i:abs(f.normal[i]))
                u,v=((1,2),(0,2),(0,1))[axis]
                for li in f.loop_indices:
                    p=mesh.vertices[mesh.loops[li].vertex_index].co
                    uv.data[li].uv=(p[u]/100.,p[v]/100.)
        obj=bpy.data.objects.new(self.name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

def front_surface(x,z):
    return -185.0+(z-14.)*2.5/39.

def open_stock_deck(obj):
    """Replace the two original front triangles with a ring. All upper tray corners/UVs stay original."""
    mesh=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    faces=[f for f in bm.faces if all(abs(-v.co.y-front_surface(v.co.x,v.co.z))<.003 for v in f.verts)
           and max(v.co.x for v in f.verts)-min(v.co.x for v in f.verts)>230 and min(v.co.z for v in f.verts)>13.9]
    assert len(faces)==2, len(faces)
    vertices={tuple(round(c,2) for c in v.co):v for f in faces for v in f.verts}
    corners=[(336.5,182.5,53.),(93.5,182.5,53.),(94.5,185.,14.),(335.5,185.,14.)]
    outer=[vertices[c] for c in corners]
    normals={tuple(tuple(round(a,5) for a in mesh.vertices[mesh.loops[i].vertex_index].co) for i in f.loop_indices):
             [mesh.corner_normals[i].vector.copy() for i in f.loop_indices] for f in mesh.polygons}
    bmesh.ops.delete(bm,geom=faces,context="FACES_ONLY")
    pts=plane(ring(111.,329.,15.25,51.50,3.3),front_surface)
    inner=[bm.verts.new((x,-y,z)) for x,y,z in pts]
    bm.verts.index_update()
    def add(vs):
        f=bm.faces.new(vs)
        f.normal_update()
        if f.normal.y>0: f.normal_flip()
        f.material_index=0
        for loop in f.loops:
            for uv in bm.loops.layers.uv.values():
                loop[uv].uv=(loop.vert.co.x/100.,loop.vert.co.z/100.)
    stride=len(inner)//4
    for j,o in enumerate(outer):
        for k in range(stride-1):
            i=j*stride+k
            add([o,inner[i],inner[i+1]])
        last=j*stride+stride-1
        nxt=(j+1)%4
        add([o,inner[last],inner[nxt*stride]])
        add([o,inner[nxt*stride],outer[nxt]])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mesh.has_custom_normals:
        corrected=[(0.,0.,0.)]*len(mesh.loops)
        for f in mesh.polygons:
            key=tuple(tuple(round(a,5) for a in mesh.vertices[mesh.loops[i].vertex_index].co) for i in f.loop_indices)
            for i,n in zip(f.loop_indices,normals.get(key,[f.normal]*len(f.loop_indices))):
                corrected[i]=n
        mesh.normals_split_custom_set(corrected)
    return len(pts)

def fixed_parts():
    frame=Part(TRACK)
    def edge(a,b,c,d,r,y):
        return plane(ring(a,b,c,d,r),y)
    # A folded lip seats on the original sloping fascia, returns into the cut and ends at the liner.
    rim=[edge(110.55,329.45,14.87,51.9,3.6,lambda x,z:front_surface(x,z)+.09),
         edge(110.55,329.45,14.87,51.9,3.6,-181.30),
         edge(110.85,329.15,15.17,51.6,3.3,-180.99),
         edge(112.0,328.0,16.15,50.56,2.7,-180.99),
         edge(112.26,327.74,16.42,50.30,2.45,-181.40),
         edge(112.26,327.74,16.42,50.30,2.45,-194.0),
         edge(111.24,328.76,15.49,51.25,3.0,-194.0),
         edge(111.24,328.76,15.49,51.25,3.0,lambda x,z:front_surface(x,z)-.12)]
    frame.loft(rim,DARK)
    # Tracks below and above the exposed door surfaces, not painted lines across the leaves.
    for y in (-182.30,-186.95):
        frame.box(112.4,327.6,y-.36,y+.36,16.55,17.22,SATIN)
        frame.box(112.4,327.6,y-.41,y+.41,49.25,50.08,DARK)
    liner=Part(LINER)
    liner.box(111.8,328.2,-256.0,-194.0,15.75,16.55,DARK)
    liner.box(111.8,328.2,-256.,-254.9,16.55,50.42,DARK)
    liner.box(111.8,112.55,-254.9,-193.8,16.55,50.44,DARK)
    liner.box(327.45,328.20,-254.9,-193.8,16.55,50.44,DARK)
    liner.box(112.55,327.45,-254.9,-193.95,49.95,50.65,DARK)
    # Centre partition starts behind both tracks; its forward folded edge can't snag the recessed cups.
    liner.slab((218.95,221.05,16.57,49.94),-194.30,-254.6,.42,.16,DARK)
    # A fixed folded personal kit inside the left locker supplies scale and a readable interior floor.
    for n,(x0,x1,z0,z1,y0,y1) in enumerate([(127.,159.1,16.56,21.5,-239.,-207.8),(128.1,159.6,20.85,26.0,-237.8,-208.4)]):
        liner.slab((x0,x1,z0,z1),y1,y0,1.95,1.35,FABRIC)
    liner.slab((139.5,143.0,16.65,25.98),-207.38,-209.25,.51,.30,DARK)
    liner.box(139.45,143.06,-208.48,-207.84,20.75,21.40,SATIN)
    return frame.object(),liner.object()

def door(is_left):
    part=Part(LEFT if is_left else RIGHT)
    grip=Part(LEFT_GRIP if is_left else RIGHT_GRIP)
    lo,hi,face=(112.87,221.34,-181.80) if is_left else (218.62,327.12,-186.45)
    z0,z1=17.44,49.03
    width=6.65
    # The stainless stile takes the finger load and abuts the painted leaf along a single small joint.
    end=hi-width if is_left else lo+width
    hull=(lo,end-.075,z0,z1) if is_left else (end+.075,hi,z0,z1)
    part.slab(hull,face,face-.67,1.15,.20,PAINT)
    gx0,gx1=(end,hi) if is_left else (lo,end)
    cx=(gx0+gx1)/2
    def pocket(rad,y,sx,sz):
        return plane(ring(cx-sx/2,cx+sx/2,34.75-sz/2,34.75+sz/2,rad),y)
    def edge(k,y):
        return plane(ring(gx0+k,gx1-k,z0+k,z1-k,max(.15,1.03-k)),y)
    # A real blind drawn pocket, open at the front, with a sloping floor and a physical rear wall.
    rim=pocket(1.52,face+.09,3.27,13.4)
    cup=[rim,edge(.28,face+.09),edge(.06,face+.04),edge(0,face-.10),edge(0,face-.47),
         edge(.13,face-.63),pocket(1.65,face-.63,3.84,14.03),
         pocket(1.38,face-2.68,3.01,12.80),pocket(1.13,face-2.81,2.62,12.31)]
    # Close the back with a front-facing floor recessed inside the formed metal cup.
    neckline=[pocket(1.05,face-2.56,2.38,12.03),pocket(1.29,face-2.40,2.80,12.50),
              pocket(1.42,face-.23,3.00,13.03),pocket(1.48,face+.02,3.13,13.22)]
    grip.loft(cup[:7],SATIN,False,False)
    # Form back face, inner floor and reverse side independently with watertight rims.
    a=grip.loop(cup[6]);b=grip.loop(cup[7]);c=grip.loop(cup[8])
    for u,v in ((a,b),(b,c)):
        for j in range(len(u)):grip.face([u[j],u[(j+1)%len(u)],v[(j+1)%len(v)],v[j]],DARK)
    grip.face(c,DARK)
    grip.loft(neckline+[rim],SATIN,False,False,materials=[DARK,DARK,SATIN,SATIN])
    grip.face(grip.loop(neckline[0]),DARK)
    # Flush thumb release under the finger well. Fine horizontal ridges belong to the moving latch.
    grip.slab((cx-1.59,cx+1.59,21.23,24.55),face+.19,face-.10,.37,.08,DARK)
    grip.slab((cx-1.40,cx+1.40,21.49,24.35),face+.30,face+.11,.26,.06,"mat_0233")
    for z in (22.14,22.58,23.02,23.46):
        grip.box(cx-1.09,cx+1.09,face+.295,face+.36,z,z+.070,SATIN)
    skin=part.object()
    handle=grip.object()
    # Coincident per-profile rings of the thin metal cup are shared only within this mesh.
    bm=bmesh.new()
    bm.from_mesh(handle.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(handle.data)
    bm.free()
    return skin,handle

def note_on_leaf(obj):
    # Geometry-only slate coloured stamped lettering, rigidly joined to the painted left leaf.
    font=bpy.data.fonts.load("C:/Windows/Fonts/msyh.ttc")
    curve=bpy.data.curves.new("Personal locker marking","FONT")
    curve.body=LABEL
    curve.font=font
    curve.size=3.15
    curve.resolution_u=2
    curve.dimensions="2D"
    curve.fill_mode="BOTH"
    mark=bpy.data.objects.new("Personal locker marking",curve)
    bpy.context.scene.collection.objects.link(mark)
    curve.materials.append(material(DARK))
    # The local text +Z normal faces the aisle (UE +Y).
    mark.rotation_euler.x=pi/2
    mark.location=(119.25,181.776,43.9)
    bpy.ops.object.select_all(action="DESELECT")
    mark.select_set(True)
    bpy.context.view_layer.objects.active=mark
    bpy.ops.object.convert(target="MESH")
    mark=bpy.context.view_layer.objects.active
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.join()

def geometry(obj):
    obj.data.calc_loop_triangles()
    vs=np.array([v.co[:] for v in obj.data.vertices])*MIRROR
    fs=[list(t.vertices) for t in obj.data.loop_triangles]
    return vs,fs

def sweep(a,b,casing):
    def tree(v,f,dx):
        return BVHTree.FromPolygons((v+(dx,0,0)).tolist(),f,all_triangles=True)
    def merged(items):
        vs,fs=[],[]
        for obj in items:
            v,f=geometry(obj)
            fs.extend((np.asarray(f)+len(vs)).tolist())
            vs.extend(v.tolist())
        return np.asarray(vs),fs
    av,af=merged(a)
    bv,bf=merged(b)
    cv,cf=merged(casing)
    fixed=tree(cv,cf,0)
    values=[]
    for side in ('left','right'):
        for dx in np.linspace(0,TRAVEL,50):
            at=tree(av,af,dx if side=='left' else 0)
            bt=tree(bv,bf,-dx if side=='right' else 0)
            values.append(len(at.overlap(bt))+len(at.overlap(fixed))+len(bt.overlap(fixed)))
    assert max(values)==0, (max(values),values[:6],values[-6:])
    return dict(travelCm=TRAVEL,strokeSamples=len(values),movingIntersections=max(values),
                leafLayerClearanceCm=round(float(av[:,1].min()-bv[:,1].max()),3),
                rearCupToPartitionCm=round(float(bv[:,1].min()+194.30),3))

def export(objects):
    outdir=OUT/"fbx"
    outdir.mkdir(exist_ok=True)
    data={}
    for obj in objects:
        row=rows[obj.name]
        pivot=np.array(row["origin"])
        v,f=geometry(obj)
        asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+obj.name
        data[obj.name]=dict(asset=asset,pivot=pivot.tolist(),sourceTriangles=row["triangles"],
                            triangles=len(f),slots=[m.name for m in obj.data.materials],sourceSlots=row["slots"],
                            uvChannels=2,bounds=[(v-pivot).min(0).tolist(),(v-pivot).max(0).tolist()])
        assert len(obj.data.uv_layers)==2,(obj.name,[q.name for q in obj.data.uv_layers])
        for vert in obj.data.vertices:
            vert.co=(np.asarray(vert.co)-pivot*MIRROR)/100.
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(outdir/(Path(asset).name+".fbx")),use_selection=True,
             object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
             apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    return data

def main():
    prior=STUDY/"turned-back-b/level-head-r2"
    source=prior/"K01-Bunk-Level-Head-R2.blend"
    assert digest(source)==json.loads((prior/"geometry.json").read_bytes())["blendSha256"]
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    board=bpy.data.objects[DECK]
    for o in list(bpy.context.scene.objects):
        if o!=board: bpy.data.objects.remove(o,do_unlink=True)
    before,_=geometry(board)
    profile=open_stock_deck(board)
    after,_=geometry(board)
    assert {tuple(v) for v in before if v[2]>53.01}=={tuple(v) for v in after if v[2]>53.01}
    frame,liner=fixed_parts()
    a,ag=door(True)
    b,bg=door(False)
    note_on_leaf(a)
    clear=sweep((a,ag),(b,bg),(board,frame,liner))
    assert clear["leafLayerClearanceCm"]>.5 and clear["rearCupToPartitionCm"]>2
    scene=OUT/"K01-Bunk-Bypass-E.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    assets=export([board,frame,liner,a,ag,b,bg])
    (OUT/"geometry.json").write_text(json.dumps(dict(design="E",sourceBlendSha256=digest(source),
          blendSha256=digest(scene),assets=assets,sweep=clear,openingOutlineVertices=profile,
          rollerAndCatch="display",desktopInstalled=False),ensure_ascii=False,indent=2),encoding="utf8")
    print("bypass door E",clear,[(k,v["triangles"]) for k,v in assets.items()],flush=True)

if __name__=="__main__": main()

