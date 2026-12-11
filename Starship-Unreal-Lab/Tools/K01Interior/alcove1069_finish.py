"""Separate the escutcheon, impact cage and turned head finishes, and broach the two screw heads."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

source = Path(bpy.data.filepath)
target = Path(sys.argv[-1])
assert target.is_absolute() and target == source.parent.with_name(source.parent.name+'69B')
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
meta = json.loads((source.parent/'changes.json').read_bytes())
assert sha(source) == meta['modelSHA256']
rows = {r['object']:r for r in meta['changes']}
prefix = 'H24 | Alcove nozzle | '
rose = bpy.data.objects[prefix+'nozzle rose, two halves']
guard = bpy.data.objects[prefix+'nozzle guard']
plate_finish = bpy.data.materials['Anodic1036']
fastener_finish = bpy.data.materials['Satin1033']
assert rose.matrix_world.is_identity
guard.data.materials[0] = fastener_finish
rose.data.materials[0] = plate_finish
rose.data.materials.append(fastener_finish)
bm = bmesh.new()
bm.from_mesh(rose.data)
front = min(v.co.z for v in bm.verts)
uv = bm.loops.layers.uv.active
for side in (-1,1):
    cx,cy = 60., -(283.+side*5.05)
    screw_faces = [f for f in bm.faces if all(math.hypot(v.co.x-cx,v.co.y-cy)<.33 for v in f.verts)]
    assert len(screw_faces)>=20
    for f in screw_faces: f.material_index=1
    face, = [f for f in screw_faces if all(abs(v.co.z-front)<.0004 for v in f.verts)]
    assert len(face.verts)==12
    outer=list(face.verts)
    bm.faces.remove(face)
    # The recess depth fits inside the existing screw cap. Twelve perimeter samples trace six flats.
    last=outer
    for radius,depth in ((.129,0.),(.112,.013),(.112,.065)):
        inside=[]
        for v in outer:
            dx,dy = v.co.x-cx,v.co.y-cy
            theta=math.atan2(dy,dx)
            r=radius*math.cos(math.pi/6)/math.cos((theta%(math.pi/3))-math.pi/6)
            inside.append(bm.verts.new((cx+r*math.cos(theta),cy+r*math.sin(theta),front+depth)))
        for i,vert in enumerate(last):
            j=(i+1)%len(last)
            f=bm.faces.new((vert,last[j],inside[j],inside[i]))
            f.material_index=1
            for loop in f.loops:loop[uv].uv=(loop.vert.co.x/32,loop.vert.co.y/32)
        last=inside
    cap=bm.faces.new(last)
    cap.material_index=1
    for loop in cap.loops:loop[uv].uv=(loop.vert.co.x/32,loop.vert.co.y/32)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_manifold for e in bm.edges)
assert min(f.calc_area() for f in bm.faces) > 1e-9
volume=bm.calc_volume(signed=True)
assert volume>0
bm.to_mesh(rose.data);bm.free()
for obj in (rose,guard):
    mesh=obj.data
    mesh.update()
    mesh.calc_loop_triangles()
    counts={}
    for tri in mesh.loop_triangles:
        mat=mesh.materials[tri.material_index].name
        counts[mat]=counts.get(mat,0)+1
    rows[obj.name].update(vertices=len(mesh.vertices),edges=len(mesh.edges),triangles=len(mesh.loop_triangles),
                         finish=mesh.materials[0].name,materialSlots=list(counts),finishTriangles=counts)
rows[rose.name]['volumeCm3']=volume
target.mkdir(exist_ok=True)
dest=target/'K01-HAB-alcove-finish69B.blend'
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(model=dest.name,ticket=dest.stem,modelSHA256=sha(dest),previous=source.name,previousSHA256=sha(source),
            triangleDelta=sum(r['triangles'] for r in rows.values()),escutcheon=dict(socketDepthCm=.065,hexRadiusCm=.112,
            trim=plate_finish.name,cage=fastener_finish.name,unchangedHead=prefix+'nozzle'))
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
print(meta['escutcheon'],rows[rose.name]['finishTriangles'])
