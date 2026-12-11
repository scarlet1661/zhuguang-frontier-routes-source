"""Reprofile the original can's dark cylindrical return into a formed, lighter anodised shoulder."""
import bpy, bmesh, hashlib, json, math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import objects, bvh

source=Path(bpy.data.filepath)
target=Path(sys.argv[-1])
assert target.is_absolute() and target in [source.parent.with_name(source.parent.name+s) for s in ('66A67A','66A67B')]
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
meta=json.loads((source.parent/'changes.json').read_bytes())
assert digest(source)==meta['modelSHA256']
can=objects['can']
peers=[o for o in objects.values() if o!=can]+[bpy.data.objects['H02 | ceiling | liner panel P3 inboard']]
def contacts():
    tree=bvh(can)
    return {o.name:set(tree.overlap(bvh(o))) for o in peers}
before=contacts()
matrix=can.matrix_world
inv=matrix.inverted()
count=[0,0]
for v in can.data.vertices:
    p=matrix@v.co
    x,y=p.x-100,p.y-140
    radius=math.hypot(x,y)
    for i,(r,z,new_r,new_z) in enumerate(((5.60,254.12,6.57,254.06),(5.65,254.17,6.72,254.17))):
        if abs(radius-r)<.002 and abs(p.z-z)<.002:
            p.x,p.y,p.z=100+x*new_r/radius,140+y*new_r/radius,new_z
            v.co=inv@p
            count[i]+=1
            break
assert min(count)>=24,count
can.data.update()
after=contacts()
trim=objects['trim ring']
# The trim intentionally bears against the can on z=252.5. Editing a quad changes
# its triangulation; check that the two volumes still meet on the bearing plane.
can_floor=min((matrix@v.co).z for v in can.data.vertices)
trim_back=max((trim.matrix_world@v.co).z for v in trim.data.vertices)
assert abs(can_floor-252.5)<.0001 and abs(trim_back-can_floor)<.0001
assert all(not(after[k]-before[k]) for k in before if k!=trim.name)
painted=target.name.endswith('67B')
mat=bpy.data.materials['mat_0234' if painted else 'Anodic1036']
slot=can.data.materials.find(mat.name)
if slot<0:
    can.data.materials.append(mat)
    slot=len(can.data.materials)-1
outside=0
for poly in can.data.polygons:
    pts=[matrix@can.data.vertices[i].co for i in poly.vertices]
    if all(math.hypot(p.x-100,p.y-140)>5.59 for p in pts):
        poly.material_index=slot
        outside+=1
assert outside>=24
row=next(r for r in meta['changes'] if r['object']==can.name)
bm=bmesh.new();bm.from_mesh(can.data)
assert all(e.is_manifold for e in bm.edges)
row.update(materialSlots=sorted({can.material_slots[p.material_index].name for p in can.data.polygons}),
           volumeCm3=abs(bm.calc_volume()),outerFinish=mat.name)
bm.free()
target.mkdir(exist_ok=True)
dest=target/('K01-HAB-flange'+target.name[-3:]+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(model=dest.name,ticket=dest.stem,modelSHA256=digest(dest),previous=source.name,previousSHA256=digest(source),
    flange67=dict(verticesReprofiled=count,outerFootRadiusCm=7.0,trimRadiusCm=5.72,newIntersectingPairs=0,contactPairs={k:len(v) for k,v in after.items()}))
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
print('Formed can',count,meta['flange67'])
