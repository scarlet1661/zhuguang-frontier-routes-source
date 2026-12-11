"""Mount the four frozen H20 mechanical light fixtures in the current habitable deck."""
from pathlib import Path
import hashlib,json,sys
import bpy,numpy as np

lab=Path(__file__).resolve().parents[2]
package=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h20-ceiling-optics'
source=Path(bpy.data.filepath)
base=source.parent
target=Path(sys.argv[-1])
assert target.is_absolute() and target.parent==base.parent and target.name==base.name+'57A'

def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

manifest=package/'SHA256SUMS.txt'
assert sha(manifest)=='0d4910b82f6910eb602952ae7347fb320506827178cc6fc96bacab436089c03d'
paths={}
for line in manifest.read_text(encoding='utf-8-sig').splitlines():
    digest,name=line.split(None,1)
    p=(package/name).resolve(strict=True)
    assert p.is_relative_to(package.resolve()) and name not in paths and sha(p)==digest,name
    paths[name]=digest
assert 'receipt.json' in paths
receipt=read(package/'receipt.json')
assert receipt['ticket']=='ZG-K01-HAB-H20-CEILING-OPTICS' and not receipt['installed'] and not receipt['clientVerified']
author_check=read(package/'check.json')
assert author_check['passed'] and not author_check['fails']
meta=read(base/'changes.json')
assert sha(source)==meta['modelSHA256']
rows=meta['changes']
original={r['object']:r for r in rows}
deleted=set()
inserted=[]
groups={}
for group in ('downlight','entry','troughs','raceway'):
    manifestName=f'changes-h20-{group}.json'
    assert manifestName in paths
    m=read(package/manifestName)
    assert m['group']==group and m['ticket']==receipt['ticket']
    assert sha(source)==m['baseline']['modelSHA256'] and paths[m['library']]==m['librarySHA256']
    assert sha(base.with_name(base.name[:-3])/'changes.json')==m['baseline']['changesSHA256']
    for r in m['delete']:
        k=r['object']
        assert k not in deleted and all(original[k][key]==r[key] for key in ('zone','finish','triangles')),k
        deleted.add(k)
        bpy.data.objects.remove(bpy.data.objects[k],do_unlink=True)
    entries={r['object']:r for r in m['changes']}
    assert set(entries)==set(m['append']) and not set(entries).intersection(original)
    collection=bpy.data.collections.new(m['collection'])
    bpy.context.scene.collection.children.link(collection)
    with bpy.data.libraries.load(str(package/m['library']),link=False) as (library,loaded):
        assert set(entries)==set(library.objects)
        loaded.objects=m['append']
    for ob in loaded.objects:
        row=entries[ob.name]
        assert not ob.parent and ob.type=='MESH' and not ob.modifiers and not ob.data.shape_keys
        assert row['action']=='add' and row['materialSlots']==[row['finish']]
        assert len(ob.data.materials)==1 and ob.data.materials[0].name.split('.')[0]==row['finish']
        assert ob.data.uv_layers.active.name==row['uvLayer']
        ob.data.materials[0]=bpy.data.materials[row['finish']]
        collection.objects.link(ob)
    bpy.context.view_layer.update()
    for ob in loaded.objects:
        row=entries[ob.name]
        ob.data.calc_loop_triangles()
        assert len(ob.data.loop_triangles)==row['triangles']
        pts=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])*[1,-1,1]
        assert np.allclose(pts.min(0),row['boundsMin'],atol=.001) and np.allclose(pts.max(0),row['boundsMax'],atol=.001),ob.name
        inserted.append(row)
    groups[group]=dict(source=paths[m['library']],parts=len(entries),delete=len(m['delete']),triangles=m['triangles'])
kept=[r for r in rows if r['object'] not in deleted]
all_rows=kept+inserted
assert len({r['object'] for r in all_rows})==len(all_rows)
assert sum(r['triangles'] for r in all_rows)-meta['triangleDelta']==sum(g['triangles']['added']-g['triangles']['deleted'] for g in groups.values())
kept_count=sum(r['object'] not in deleted for r in rows[:meta['retained']])
target.mkdir(exist_ok=True)
dest=target/('K01-HAB-'+target.name+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(ticket=dest.stem,model=dest.name,modelSHA256=sha(dest),previous=source.name,previousSHA256=sha(source),
            changes=all_rows,parts=len(all_rows),retained=kept_count,triangleDelta=sum(r['triangles'] for r in all_rows),
            ceilingOptics=dict(manifest=sha(manifest),receipt=paths['receipt.json'],groups=groups))
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
print('Ceiling optics integrated',groups,len(all_rows))
