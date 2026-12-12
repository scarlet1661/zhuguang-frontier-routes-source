"""H24. Replace early delivery, join both mouldings and keep serviceable heads."""
import sys,math
from pathlib import Path
import bpy,bmesh
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load,read,sha,measure,save
src,meta,rows=load()
assert meta['modelSHA256']=='bfcfb18bc147e80c79043a6011cd167ddc08713bd9264971d2433c638d671eb3'
dst=Path(sys.argv[-1])
pkg=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1'
hashes={
    'detector':'33fce9dda8472b216b6da92b2cc1991a6dba031d0005416e7f2e43a394eed922',
    'nozzle':'103a1e5068883dcca5980fbf48a57b5ad53cc50dd8d7056d8a97949b1736c055',
    'closure-r2':'4d88ad395cdbc6e9af8be8c164a2b7461a297a4549bf279b763458ffe1312ecb'}
library={}
applied=set()
mats=bpy.data.materials
for group,expected in hashes.items():
    folder=pkg/('candidate-h24-alcove-liner-fit' if group=='closure-r2' else 'candidate-h24-airlock-ceiling-service')
    path=folder/f'changes-h24-alcove-{group}.json'
    d=read(path)
    file=folder/d['library']
    assert expected==sha(file)==d['librarySHA256']
    library.update({file.name:expected,path.name:sha(path)})
    records={r['object']:r for r in d['changes']}
    for name in records:
        assert name.startswith('H24 | Alcove ') and name not in applied and name in rows
        assert rows[name]['zone']==records[name]['zone']
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
    with bpy.data.libraries.load(str(file),link=False) as (a,b):
        assert set(a.objects)==records.keys()
        b.objects=list(records)
    for o in b.objects:
        r=records[o.name]
        bpy.context.scene.collection.objects.link(o)
        o.data.calc_loop_triangles()
        assert o.matrix_world.is_identity and o.type=='MESH' and o.parent is None
        assert len(o.data.loop_triangles)==r['triangles'] and len(o.data.vertices)==r['vertices']
        assert len(o.data.materials)==1 and o.data.materials[0].name.split('.')[0]==r['finish']
        o.data.materials[0]=mats[r['finish']]
        rows[o.name]=r
        applied.add(o.name)
assert len(applied)==23
# Follow the actual top and bottom contact lines. Topology on the two end profiles
# corresponds corner-for-corner; a quintic bend is tangent at both mating parts.
header=bpy.data.objects['H24 | Alcove closure | ceiling angle, door header']
base=[(306.3,276.),(307.5,276.),(307.5,274.8),(307.32,274.8),(306.3,275.82)]
slope=38/60
Y=lambda z:272+(298-z)/slope
u=math.atan(slope)
end=[(Y(276)-1.2,276.),(Y(276),276.),(Y(274.8),274.8),
     (Y(274.8)-.18*math.sin(u),274.8-.18*math.cos(u)),(Y(276)-1.2,275.82)]
bm=bmesh.new()
bm.from_mesh(header.data)
uv=bm.loops.layers.uv.active
for sign in (-1,1):
    rim=[min(bm.verts,key=lambda v:(v.co.x-sign*108.8)**2+(v.co.y+y)**2+(v.co.z-z)**2) for y,z in base]
    assert len(set(rim))==5
    faces=[f for f in bm.faces if set(f.verts)<=set(rim)]
    assert sum(len(f.verts)-2 for f in faces)==3
    bmesh.ops.delete(bm,geom=faces,context='FACES')
    for i in range(1,21):
        t=i/20
        v=t**3*(10-15*t+6*t*t)
        x=sign*(108.8+3.2*t)
        nxt=[bm.verts.new((x,-(y+v*(ey-y)),z+v*(ez-z))) for (y,z),(ey,ez) in zip(base,end)]
        for j in range(5):
            k=(j+1)%5
            f=bm.faces.new((rim[j],rim[k],nxt[k],nxt[j]))
            f.smooth=True
            for loop in f.loops:
                pt=loop.vert.co
                loop[uv].uv=(pt.x/32,(pt.z if j in (1,4) else -pt.y)/32)
            bm.edges.get((rim[j],nxt[j])).smooth=False
        rim=nxt
    cap=bm.faces.new(rim)
    for l in cap.loops:l[uv].uv=(-l.vert.co.y/32,l.vert.co.z/32)
    for e in cap.edges:e.smooth=False
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(header.data)
bm.free()
rows[header.name].pop('changedFromDelivered',None)
rows[header.name]['contact']='Top at z276; both ends loft from x +/-108.8 to the r2 scribed shoulders at +/-112.'
prefix='H24 | Alcove nozzle | '
rose=bpy.data.objects[prefix+'nozzle rose, two halves']
guard=bpy.data.objects[prefix+'nozzle guard']
# Reuse the cockpit clip-steel on the cage. No routed grain on the small die-cast rose.
rose.data.materials[0]=mats['graphite']
rose.data.materials.append(mats['mat_0034'])
guard.data.materials[0]=mats['mat_0238']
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
bm.to_mesh(rose.data)
bm.free()
# Use a local, short tile on castings. Avoid >8 tiled offsets in half-precision UV buffers.
changed=[header,rose,guard]
for name in sorted(applied):
    o=bpy.data.objects[name]
    if not (o==rose or rows[name]['finish']=='mat_0232'):continue
    mesh=o.data
    mesh.update()
    uv=mesh.uv_layers.active.data
    for f in mesh.polygons:
        if f.material_index!=0:continue
        axis=max(range(3),key=lambda k:abs(f.normal[k]))
        i,j=[k for k in range(3) if k!=axis]
        for l in f.loop_indices:
            pt=mesh.vertices[mesh.loops[l].vertex_index].co
            uv[l].uv=((pt[i]-(60 if pt.x>0 else -60,-283,275)[i])/11,(pt[j]-(60 if pt.x>0 else -60,-283,275)[j])/11)
    if o not in changed:changed.append(o)
bpy.context.view_layer.update()
for o in changed:measure(o,rows[o.name])
meta.update(alcoveInputs=library,escutcheon=dict(socketDepthCm=.065,hexRadiusCm=.112,trim='graphite',
            cage='mat_0238',screws='mat_0034',unchangedHead=prefix+'nozzle'),junction=dict(
            startCm=108.8,endCm=112.,vertexRings=21,palette='original trim + graphite rose + R34 steel'))
save(src,meta,rows,dst,'K01-HAB-alcove72A.blend')
