"""R34 cargo placard / mounted to measured ship-space surfaces."""
from pathlib import Path
import sys, json, hashlib, math
import bpy,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

out, change = map(Path,sys.argv[-2:])
src=Path(bpy.data.filepath)
assert out.is_absolute() and change.is_absolute() and src.stem=='K01-HOLD-C01'
out.parent.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
old=json.loads((src.parent/'changes.json').read_bytes())
assert old['modelSHA256']==sha(src)
parts=old['changes']
kept=len(parts)
coll=bpy.data.collections.new("C02 | field fittings")
bpy.context.scene.collection.children.link(coll)
metal,steel,bright,seal,rail,trim,blue,amber="mat_0238","mat_0003","mat_0081","mat_0027","mat_0233","mat_0004","graphite","amber"
for key,color in [(blue,(.06,.13,.19,1)),(amber,(.83,.34,.03,1)),(bright,(.58,.61,.63,1))]:
    if not bpy.data.materials.get(key):
        bpy.data.materials.new(key).diffuse_color=color
def emit(label,mat,bm,bevel=0,smooth=False):
    if bevel:
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=3,affect="EDGES",clamp_overlap=True)
    for v in bm.verts: v.co.y*=-1
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.normal_update()
    assert bm.calc_volume(signed=True)>0,label
    if smooth:
        for face in bm.faces:face.smooth=len(face.verts)==4
        for edge in bm.edges:edge.smooth=edge.calc_face_angle(0)<.65
    assert all(e.is_manifold for e in bm.edges),label
    mesh=bpy.data.meshes.new(label)
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    bm.to_mesh(mesh);bm.free();mesh.update()
    o=bpy.data.objects.new('C02 | '+zone+' | '+label,mesh);coll.objects.link(o)
    pts=[(v.co.x,-v.co.y,v.co.z) for v in mesh.vertices]
    parts.append(dict(object=o.name,action='add',zone=zone,finish=mat,triangles=sum(len(f.vertices)-2 for f in mesh.polygons),
        boundsMin=[round(min(c),4) for c in zip(*pts)],boundsMax=[round(max(c),4) for c in zip(*pts)],support=support))
def block(name,mat,c,d,r=.12,tilt=0):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=Vector(c)+Matrix.Rotation(tilt,3,'X')@Vector([a*b for a,b in zip(v.co,d)])
    emit(name,mat,bm,r)
def pipe(name,mat,points,r,n=16,hollow=False):
    path=list(map(Vector,points));bm=bmesh.new();rings=[]
    t=(path[1]-path[0]).normalized();u=t.orthogonal().normalized()
    for i,p in enumerate(path):
        tangent=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        u=t.rotation_difference(tangent)@u;t=tangent
        v=t.cross(u)
        radius=r if isinstance(r,(float,int)) else r[i]
        rings.append([bm.verts.new(p+radius*(u*math.cos(math.tau*k/n)+v*math.sin(math.tau*k/n))) for k in range(n)])
    if hollow:
        rings.append(rings[0])
    else:
        for row in (rings[0],rings[-1]):bm.faces.new(row)
    for a,b in zip(rings,rings[1:]):
        for k in range(n):bm.faces.new([a[k-1],a[k],b[k],b[k-1]])
    emit(name,mat,bm,0,n>=14)
def pin(name,mat,a,b,r,n=16):pipe(name,mat,[a,b],r,n)
def curve(p,q,r,s,n=18):
    return [Vector(p)*(1-t)**3+Vector(q)*(3*t*(1-t)**2)+Vector(r)*(3*t*t*(1-t))+Vector(s)*t**3 for t in [i/n for i in range(n+1)]]
def sleeve(name,mat,x,y,z,h,r,inner,n=40):
    bm=bmesh.new();rows=[]
    for a,b in ((r,z),(r,z+h),(inner,z+h),(inner,z)):
        rows.append([bm.verts.new((x+a*math.cos(i*math.tau/n),y+a*math.sin(i*math.tau/n),b)) for i in range(n)])
    for a,b in zip(rows,rows[1:]+rows[:1]):
        for k in range(n):bm.faces.new([a[k-1],a[k],b[k],b[k-1]])
    emit(name,mat,bm,0,True)

def boss(x,y,z,sign=1):
    pipe('countersunk sleeve',metal,[(x,y+sign*i,z) for i in (0,.08,.16,.23)],[.74,.74,.67,.54],24)
    pin('recess',seal,(x,y+sign*.23,z),(x,y+sign*.26,z),.29,6)
zone="Cargo display saddle";support="part_02963 / part_02401 upper wall Y308.60"
# A sectioned carrier with returned feet clears the C01 centre rib at X -563.
for x in (-632,-531):
    block("pad",seal,(x,308.05,170),(10,1.08,40),.39)
    block("anchor plate",rail,(x,306.81,170),(9,1.4,39),.58)
    for z in (155,185):
        block("folded Z return",steel,(x,303.68,z),(7,4.86,4.6),.82)
    block("outer hooked clip",metal,(x,299.45,196.55),(6.4,7.5,1.1),.37)
    block("hook foot",rail,(x,302.42,191.5),(6.4,1.5,9.2),.45)
    block("front lip",steel,(x,296.18,193.44),(6.4,1.12,6.14),.5)
    boss(x,295.62,193,-1)
    for z in (148.5,188.5):
        pin("shoulder washer",rail,(x,296.75,z),(x,296.42,z),1.33,32)
        boss(x,296.42,z,-1)
for z in (145,195):
    block("fascia edge",'mat_0234',(-580,296.52,z),(98,.45,1.15),.19)
for x in (-646.2,-513.8):
    block("corner return",metal,(x,296.44,170),(1.44,.60,47),.27)
block("frame sill",rail,(-580,298.83,143.4),(132,4.8,1.2),.48)
block("indicator rim",seal,(-625,296.24,170),(6.4,1,13),.39)
for z,m in ((174,steel),(170,amber),(166,rail)):
    pin("annunciator seat",metal,(-625,295.74,z),(-625,295.35,z),1.48,28)
    pin("annunciator lens",m,(-625,295.35,z),(-625,295.12,z),1.08,28)
for z in range(158,183,4):
    block("vent lip",rail,(-532,296.4,z),(9.4,.7,1.3),.27)
bpy.context.view_layer.update()
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from surface1030 import load_meshes
def tree(o):
    v=np.array([tuple(o.matrix_world@q.co) for q in o.data.vertices])*[1,-1,1]
    return v.min(0), v.max(0), BVHTree.FromPolygons(v,[f.vertices[:] for f in o.data.polygons])
add={o.name:tree(o) for o in coll.objects}
hit=[]
def test(key,v,ix):
    lo,hi=v.min(0),v.max(0)
    t=None
    for name,(a,b,tr) in add.items():
        if (np.minimum(hi,b)-np.maximum(lo,a)<.003).any():continue
        if t is None:t=BVHTree.FromPolygons(v.tolist(),ix.tolist(),all_triangles=True)
        crosses=t.overlap(tr)
        if crosses:hit.append([key,name,len(crosses)])

for row in parts[:kept]:
    o=bpy.data.objects[row['object']]
    test(o.name,np.array([tuple(o.matrix_world@q.co) for q in o.data.vertices])*[1,-1,1],np.array([t.vertices[:] for t in o.data.loop_triangles]))
print('CONTACTS',len(hit),hit[:6])
change.with_name('contacts.json').write_text(json.dumps(hit,indent=1))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
old.update(ticket=old['ticket'], revision='C02',author='Codex',previous=src.name,previousSHA256=sha(src),model=out.name,modelSHA256=sha(out),changes=parts,parts=len(parts),retained=kept,triangleDelta=sum(p['triangles'] for p in parts))
change.write_text(json.dumps(old,ensure_ascii=False,indent=1))
print('C02',len(parts),kept,old['triangleDelta'])
import shutil
shutil.copyfile(src.parent/'cargo-mounts.json',out.parent/'cargo-mounts.json')
