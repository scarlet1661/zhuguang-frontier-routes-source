"""H22 seat load + relieved seat pan. Keep the rest of the 48B3R cabin byte-identifiable in the change list."""
import json,sys,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
src=Path(bpy.data.filepath)
root=src.parent.parent
target=Path(sys.argv[-1])
assert target.is_absolute() and target.parent==root and target.name==src.parent.name+'50A'
assert src.parent.name.endswith('47CD48B3R')
library=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
meta=read(src.parent/'changes.json')
assert sha(src)==meta['modelSHA256']==read(src.parent/'acceptance1048.json')['model']
rows=meta['changes']
retained=meta['retained']
baseline=root/src.parent.name.split('47CD')[0]
chairs=bpy.data.collections.new('H22 | dining seat assembly')
bpy.context.scene.collection.children.link(chairs)
added={}
motions={}
checks={}
for name,checksum in [('load','ebc78e90af46eb85565848e038858dd22eae3eb9b2fa8bef038bd0c4b2d8bf0f'),
                      ('frame-r2','5e2fbaf575a4df4008870534810c3f7ef9e1af4a160f4156c69f54b60d454fe4')]:
    pkg=library/('candidate-h22-seat-'+name)
    sums=pkg/'SHA256SUMS.txt'
    assert sha(sums)==checksum
    for line in sums.read_text().splitlines():
        h,k=line.split(None,1)
        assert (pkg/k).resolve().is_relative_to(pkg.resolve()) and sha(pkg/k)==h
    spec=read(next(pkg.glob('changes*.json')))
    result=read(pkg/'check.json')
    receipt=read(pkg/'receipt.json')
    assert not receipt['installed'] and not receipt['clientVerified'] and not result['fails']
    assert spec['ticket']==receipt['ticket']==result['ticket']=='ZG-K01-HAB-H22-SEAT-'+name.upper()
    assert sha(pkg/spec['library'])==result['librarySHA256']==spec['librarySHA256']==receipt['librarySHA256']
    assert sha(baseline/spec['baseline']['model'])==spec['baseline']['modelSHA256']
    assert sha(baseline/'changes.json')==spec['baseline']['changesSHA256']
    if name=='frame-r2':
        assert len(result['lockingLinkEyes'])==2
        assert not any(row['crossingTriangles'] or row['verticesInsideThePan'] for row in result['lockingLinkEyes'].values())
        assert result['panSolid']['closed'] and not result['panSolid']['selfCrossingTriangles']
        walk=result['loadWalk']['crossingByStep']
        assert len(walk)==result['loadWalk']['steps']==42
        for index,(phase,t,crossings) in enumerate(walk):
            assert phase==('loading' if index<21 else 'rebound') and not crossings
            assert abs(t-min(index,41-index)/20)<1e-6
    checks[name]=dict(manifest=checksum,receipt=sha(pkg/'receipt.json'),ticket=spec['ticket'],library=receipt['librarySHA256'])
    for item in spec['delete']:
        matches=[r for r in rows[:retained] if r['object']==item['object']]
        assert len(matches)==1 and all(item[k]==matches[0][k] for k in ['zone','finish','triangles'])
        rows.remove(matches[0])
        retained-=1
        bpy.data.objects.remove(bpy.data.objects[item['object']],do_unlink=True)
    entries={r['object']:r for r in spec['changes']}
    with bpy.data.libraries.load(str(pkg/spec['library']),link=False) as (source,sink):
        assert set(source.objects)==set(entries)==set(spec['append'])
        sink.objects=list(entries)
    for ob in sink.objects:
        r=entries[ob.name]
        mesh=ob.data
        assert ob.type=='MESH' and not ob.parent and not ob.modifiers and not ob.animation_data and not mesh.shape_keys
        assert len(mesh.materials)==1 and mesh.materials[0].name.split('.')[0]==r['finish']
        assert mesh.uv_layers.active.name==r['uvLayer'] and r['action']=='add'
        mesh.materials[0]=bpy.data.materials[r['finish']]
        chairs.objects.link(ob)
        mesh.calc_loop_triangles()
        assert len(mesh.loop_triangles)==r['triangles']
        verts=np.array([tuple(ob.matrix_world@v.co) for v in mesh.vertices])*[1,-1,1]
        assert np.allclose(verts.min(0),r['boundsMin'],atol=.001) and np.allclose(verts.max(0),r['boundsMax'],atol=.001)
        added[ob.name]=verts
        if name=='load':
            path=pkg/spec['load']['files'][ob.name]
            with np.load(path,allow_pickle=False) as a:
                assert np.max(np.abs(verts-a['position']))<.001
                delta=a['loaded']-a['position']
                if 'cushion' in ob.name:
                    assert -2.54<delta[:,2].min()<-2.53
                    attr=mesh.attributes.new('Seat load cm','FLOAT_VECTOR','POINT')
                    attr.data.foreach_set('vector',delta.astype('f4').ravel())
                else:assert not np.any(delta)
                motions[ob.name]=delta
        rows.append(r)
assert len(added)==15 and len(rows)==meta['parts']+10 and len(motions)==2
def tree(ob,verts):
    ob.data.calc_loop_triangles()
    return BVHTree.FromPolygons(verts.tolist(),[t.vertices[:] for t in ob.data.loop_triangles],all_triangles=True)
bpy.context.view_layer.update()
test={}
for r in rows:
    k=r['object']
    if k in motions or not (k in added or ('Dining' in k and min(r['boundsMin'][2],r['boundsMax'][2])<56)):continue
    ob=bpy.data.objects[k]
    pts=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])*[1,-1,1]
    test[k]=tree(ob,pts)
for k in motions:
    for t in np.linspace(0,1,21) if np.any(motions[k]) else [0]:
        v=added[k]+t*motions[k]
        b=tree(bpy.data.objects[k],v)
        # Count penetrations into rigid links, separately from coplanar rest contacts.
        for n,q in test.items():
            if not any(token in n for token in ['link bar','link bracket','locking link','pivot hardware','seat rim']):continue
            hits=b.overlap(q)
            assert not hits,(k,n,t,len(hits))
target.mkdir(exist_ok=True)
dest=target/('K01-HAB-'+target.name+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(previous=src.name,previousSHA256=sha(src),ticket=dest.stem,model=dest.name,modelSHA256=sha(dest),
            parts=len(rows),retained=retained,seatLibraries=checks,triangleDelta=sum(r['triangles'] for r in rows))
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
print('CHAIR',len(added),len(rows),meta['triangleDelta'],len(test),'neighbours')
