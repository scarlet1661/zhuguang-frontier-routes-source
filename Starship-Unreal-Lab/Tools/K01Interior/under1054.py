"""Bring the two fixed dining pivots and welded foot assemblies into 53B. Ignore the obsolete proxy for the bag."""
import hashlib,json,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from surface1030 import transforms

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def tree(v,i):return BVHTree.FromPolygons(v.tolist(),i.tolist(),all_triangles=True)
src=Path(bpy.data.filepath)
root=src.parent.parent
target=Path(sys.argv[-1])
assert target.is_absolute() and target.parent==root and target.name==src.parent.name+'54A'
assert src.parent.name.endswith('50A52A53B')
pkg=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h22-seat-undercarriage'
manifest=pkg/'SHA256SUMS.txt'
assert sha(manifest)=='1404be1d625b59831e264334b60e83ab912c35ed5b3d75f4379b375692a3e612'
for line in manifest.read_text(encoding='utf-8-sig').splitlines():
    h,k=line.split(None,1)
    assert (pkg/k).resolve().is_relative_to(pkg.resolve()) and sha(pkg/k)==h
m=read(pkg/'changes-h22-undercarriage.json')
receipt=read(pkg/'receipt.json')
check=read(pkg/'check.json')
assert not check['fails'] and not receipt['installed'] and not receipt['clientVerified']
assert receipt['ticket']==m['ticket']==check['ticket']=='ZG-K01-HAB-H22-SEAT-UNDERCARRIAGE'
assert read(pkg/'kept.json')['passed']
assert sha(pkg/m['library'])==m['librarySHA256']==check['librarySHA256']
base=root/src.parent.name[:-6]
assert sha(base/'changes.json')==m['baseline']['changesSHA256']
assert sha(base/m['baseline']['model'])==m['baseline']['modelSHA256']
meta=read(src.parent/'changes.json')
assert sha(src)==meta['modelSHA256'] and m['dependsOn']['seatLibraries']==meta['seatLibraries']
old={r['object']:r for r in read(base/'changes.json')['changes']}
entries={r['object']:r for r in m['changes']}
drop={r['object']:r for r in m['delete']}
assert len(drop)==12 and len(entries)==18 and not set(entries).intersection(drop)
rows=[]
retained=0
for i,r in enumerate(meta['changes']):
    k=r['object']
    if k in drop:
        assert old[k]==r and all(drop[k][a]==r[a] for a in ('zone','finish','triangles'))
        bpy.data.objects.remove(bpy.data.objects[k],do_unlink=True)
    else:
        rows.append(r)
        retained+=int(i<meta['retained'])
assert len(rows)==len(meta['changes'])-12 and retained==meta['retained']-6
scene=bpy.context.scene
collection=bpy.data.collections.new(m['collection'])
scene.collection.children.link(collection)
with bpy.data.libraries.load(str(pkg/m['library']),link=False) as (s,d):
    assert set(s.objects)==set(entries)==set(m['append'])
    d.objects=list(entries)
for o in d.objects:
    r=entries[o.name]
    assert o.type=='MESH' and not o.parent and not o.modifiers and not o.animation_data and not o.data.shape_keys
    assert len(o.data.materials)==1 and o.data.materials[0].name.split('.')[0]==r['finish']
    assert o.data.uv_layers.active.name==r['uvLayer'] and r['action']=='add'
    o.data.materials[0]=bpy.data.materials[r['finish']]
    collection.objects.link(o)
    rows.append(r)
bpy.context.view_layer.update()
# Read the actual vertices. part_00181 origin did not move with the mesh.
probe=root/('probe54-M02R2-'+src.parent.name+'-C02')/'geometry.json'
bag={}
for item in read(probe)['items']:
    assert item['visible'] and not item['ownerHidden'] and not item['hiddenInGame']
    v=transforms(item)
    idx=np.array(item['lod0Indices']).reshape(-1,3)
    assert len(idx) and v[:,0].min()>315
    bag[item['queryId']]=(tree(v,idx),v.min(0),v.max(0))
assert len(bag)==4
gaps=[]
contacts={}
for r in rows:
    k=r['object']
    if k not in entries and (r['boundsMax'][0]<315 or r['boundsMin'][0]>391 or r['boundsMax'][1]<208 or r['boundsMin'][1]>289 or r['boundsMin'][2]>84):continue
    o=bpy.data.objects[k]
    mesh=o.data
    mesh.calc_loop_triangles()
    pts=np.array([tuple(o.matrix_world@v.co) for v in mesh.vertices])*[1,-1,1]
    if k in entries:
        assert len(mesh.loop_triangles)==r['triangles']
        assert np.allclose(pts.min(0),r['boundsMin'],atol=.001) and np.allclose(pts.max(0),r['boundsMax'],atol=.001)
    b=tree(pts,np.array([t.vertices[:] for t in mesh.loop_triangles]))
    for part,(t,lo,hi) in bag.items():
        hits=b.overlap(t)
        if k.startswith('H22 | Seat undercarriage |'):
            assert not hits,(part,k)
            gaps.append(float(lo[0]-pts[:,0].max()))
        if hits:contacts.setdefault(k,{})[part]=len(hits)
assert len(gaps)==64 and min(gaps)>60
assert len(bpy.data.objects['H22 | Folding seat | seat cushion'].data.attributes['Seat load cm'].data)==8315
target.mkdir(exist_ok=True)
dest=target/('K01-HAB-'+target.name+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
assert sum(r['triangles'] for r in rows)==meta['triangleDelta']+8848
meta.update(previous=src.name,previousSHA256=sha(src),ticket=dest.stem,model=dest.name,modelSHA256=sha(dest),changes=rows,
            parts=len(rows),retained=retained,underFrame=dict(manifest=sha(manifest),library=sha(pkg/m['library']),receipt=sha(pkg/'receipt.json')),
            triangleDelta=sum(r['triangles'] for r in rows))
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
audit=dict(readback=sha(probe),gapMinXcm=min(gaps),pairs=len(gaps),hardwareHits=0,otherContacts=contacts)
(target/'bag-check.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
print('UNDERFRAME',min(gaps),len(contacts),meta['triangleDelta'])
