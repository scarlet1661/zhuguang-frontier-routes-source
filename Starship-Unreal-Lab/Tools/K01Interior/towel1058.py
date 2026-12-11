"""Move just the folded towel and its selvedge to the verified left-crest profile."""
from pathlib import Path
import json,hashlib,sys
import bpy,numpy as np

def read(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

src=Path(bpy.data.filepath)
p=src.parent
out=Path(sys.argv[-1])
assert p.name.endswith('55B57A') and out.is_absolute() and out==p.with_name(p.name+'58A')
prep=p.with_name(p.name.split('53B54A')[0]+'58-towel')
profile=read(prep/'towel.json')
assert sha(prep/profile['model'])==profile['sha256'] and profile['beforeAfterCrownCm'][1]<profile['beforeAfterCrownCm'][0]
meta=read(p/'changes.json')
assert meta['modelSHA256']==sha(src)==read(p/'trial57.json')['model']
rows={r['object']:r for r in meta['changes']}
target_rows=profile['changes']
names=[r['object'] for r in target_rows]
assert len(names)==2 and all('Rail towel' in n for n in names)
with bpy.data.libraries.load(str(prep/profile['model']),link=False) as (library,loaded):
    assert set(library.objects)==set(names)
    loaded.objects=names.copy()
for name,patch,entry in zip(names,loaded.objects,target_rows,strict=True):
    ob=bpy.data.objects[name]
    mesh=ob.data
    assert len(mesh.vertices)==len(patch.data.vertices) and ob.matrix_world==patch.matrix_world
    assert entry['triangles']==rows[name]['triangles']
    points=np.zeros(len(mesh.vertices)*3,dtype='f4');patch.data.vertices.foreach_get('co',points)
    mesh.vertices.foreach_set('co',points);mesh.update()
    rows[name].update(boundsMin=entry['boundsMin'],boundsMax=entry['boundsMax'])
    bpy.data.objects.remove(patch,do_unlink=True)
out.mkdir(exist_ok=True)
dest=out/('K01-HAB-'+out.name+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(previous=src.name,previousSHA256=sha(src),ticket=dest.stem,model=dest.name,modelSHA256=sha(dest),
            railGather=profile['railGather'],leftCrest=dict(source=profile['sha256'],beforeAfterCrownCm=profile['beforeAfterCrownCm']))
(out/'changes.json').write_text(json.dumps(meta,indent=1,ensure_ascii=False),encoding='utf8')
print('Left towel crest applied to optics candidate',meta['leftCrest'])
