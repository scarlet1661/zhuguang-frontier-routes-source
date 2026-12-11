"""Mount four replacement handbooks on the measured bedhead shelf, preserving the seat load attribute."""
import sys,bpy,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
src=Path(bpy.data.filepath)
target=Path(sys.argv[-1])
lab=Path(__file__).resolve().parents[2]
lib=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h23-bed-reading'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_bytes())
manifest=lib/'SHA256SUMS.txt'
assert sha(manifest)=='9e48a408dfa91a36afdfe50feddaaa0e9638a72bd42f86744c733b33fe154f14'
lines=manifest.read_text().splitlines()
assert len(lines)==28
for ln in lines:
    h,key=ln.split(None,1)
    assert (lib/key).resolve().is_relative_to(lib.resolve()) and sha(lib/key)==h
m=load(lib/'changes-h23-reading.json')
r=load(lib/'receipt.json')
check=load(lib/'check.json')
assert not r['installed'] and not r['clientVerified'] and not check['fails']
assert m['ticket']==r['ticket']==check['ticket']=='ZG-K01-HAB-H23-BED-READING'
assert m['librarySHA256']==r['librarySHA256']==check['librarySHA256']==sha(lib/m['library'])
meta=load(src.parent/'changes.json')
assert sha(src)==meta['modelSHA256']==load(src.parent/'inspection1050.json')['model']
assert src.parent.name.endswith('48B3R50A') and target.is_absolute() and target.parent==src.parent.parent and target.name==src.parent.name+'52A'
base=src.parent.parent/src.parent.name[:-3]
assert sha(base/m['baseline']['model'])==m['baseline']['modelSHA256']
assert sha(base/'changes.json')==m['baseline']['changesSHA256']
old={o['object']:o for o in load(base/'changes.json')['changes']}
rows=meta['changes']
removed=set()
assert len(m['delete'])==28
for drop in m['delete']:
    name=drop['object']
    assert name.startswith('H14 | Sleep | ')
    item,=[o for o in rows[:meta['retained']] if o['object']==name]
    assert old[name]==item and all(drop[k]==item[k] for k in ['triangles','zone','finish','boundsMin','boundsMax'])
    removed.add(name)
    rows.remove(item)
    meta['retained']-=1
    bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
keep=[o for o in rows if 'Book cradle' in o['object'] or 'Tape cradle' in o['object']]
assert len(keep)==12 and all(old[o['object']]==o for o in keep)
collection=bpy.data.collections.new(m['collection'])
bpy.context.scene.collection.children.link(collection)
append={o['object']:o for o in m['changes']}
with bpy.data.libraries.load(str(lib/m['library']),link=False) as (source,out):
    assert set(source.objects)==set(append)==set(m['append']) and len(append)==11
    out.objects=list(append)
for ob in out.objects:
    rec=append[ob.name]
    mesh=ob.data
    assert ob.type=='MESH' and not ob.parent and not ob.animation_data and not ob.modifiers and not mesh.shape_keys
    assert rec['zone']=='Sleep' and rec['action']=='add' and mesh.uv_layers.active.name==rec['uvLayer']
    assert len(mesh.materials)==1 and mesh.materials[0].name.split('.')[0]==rec['finish']
    mesh.materials[0]=bpy.data.materials[rec['finish']]
    mesh.calc_loop_triangles()
    assert len(mesh.loop_triangles)==rec['triangles']
    collection.objects.link(ob)
    rows.append(rec)
bpy.context.view_layer.update()
trees={}
touch={}
for rec in keep+m['changes']:
    ob=bpy.data.objects[rec['object']]
    v=np.array([tuple(ob.matrix_world@x.co) for x in ob.data.vertices])*[1,-1,1]
    assert np.allclose(v.min(0),rec['boundsMin'],atol=.001) and np.allclose(v.max(0),rec['boundsMax'],atol=.001)
    if ob.name in append:
        assert v[:,2].min()>105.199 and v[:,2].max()<133.8 and v[:,1].min()>-305.92
        if 'case' in ob.name:
            touch[ob.name]=int((abs(v[:,2]-105.2)<.0001).sum())
            assert touch[ob.name]>=3
    ob.data.calc_loop_triangles()
    t=BVHTree.FromPolygons(v.tolist(),[f.vertices[:] for f in ob.data.loop_triangles],all_triangles=True)
    if ob.name in append:
        for k,other in trees.items():
            hits=t.overlap(other)
            assert not hits,(k,ob.name,len(hits))
    trees[ob.name]=t
assert len(touch)==4 and sum('book stop' in k for k in append)==2 and len(rows)==3379
assert len(bpy.data.objects['H22 | Folding seat | seat cushion'].data.attributes['Seat load cm'].data)==8315
target.mkdir(exist_ok=True)
dest=target/('K01-HAB-'+target.name+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(previous=src.name,previousSHA256=sha(src),ticket=dest.stem,model=dest.name,modelSHA256=sha(dest),
            parts=len(rows),readingSet=dict(manifest=sha(manifest),feet=touch,source=sha(lib/m['library'])),
            triangleDelta=sum(r['triangles'] for r in rows))
assert meta['triangleDelta']==1173228
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
print(meta['readingSet'])
