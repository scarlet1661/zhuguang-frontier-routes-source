"""Merge Claude's two 1080 libraries into the aft airlock candidate, preserving real attachment sets."""
import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load,read,measure,save,sha
src,info,rows=load()
dst=Path(sys.argv[-1])
assert dst.name==src.parent.name+'83A' and src.stem=='K01-HAB-carrier81A'
q=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h24-loaded-metal-seats'
manifest=q/'SHA256SUMS.txt'
assert sha(manifest)=='c449cfbf560afe342d0c9f79a390f2cc1bd6c4715a1efd254662964a04c2b305'
hashes={}
for line in manifest.read_text('utf-8-sig').splitlines():
    h,k=line.split(maxsplit=1)
    assert (q/k).resolve().is_relative_to(q) and k not in hashes and sha(q/k)==h,k
    hashes[k]=h
assert len(hashes)==53 and set(hashes)=={p.relative_to(q).as_posix() for p in q.rglob('*') if p.is_file() and p!=manifest}
r=read(q/'receipt.json')
check=read(q/'check.json')
assert not r['clientVerified'] and not r['installed']
base=read(src.parent.parent/src.parent.name.removesuffix("79B78A81A")/'changes.json')
assert r['baseline']['sha256']==check['baselineSHA256']==base['modelSHA256']
stock={x['object']:x for x in base['changes']}
proof=dict(hash=sha(manifest),receipt=hashes['receipt.json'],changed=[],files=len(hashes),delta=0)
for lib,rec in r['libraries'].items():
    group=rec['group']
    assert check['groups'][group]['pairsByKind']['crossing']==0
    delta=read(q/rec['changes'])
    assert hashes[lib]==rec['sha256']==delta['librarySHA256'] and not delta['newFinishes']
    new={x['object']:x for x in delta['changes']}
    assert set(new)==set(rec['objects'])==set(delta['delete'])==set(delta['append']) and len(new)==2
    collections={}
    for name,record in new.items():
        assert rows[name]==stock[name] and rows[name]['action']=='add'
        old=bpy.data.objects[name]
        collections[name]=list(old.users_collection)
        assert sorted(c.name for c in collections[name])==sorted(record['linkInto']),name
        bpy.data.objects.remove(old,do_unlink=True)
    with bpy.data.libraries.load(str(q/lib),link=False) as (a,b):
        assert set(a.objects)==set(new)
        b.objects=list(new)
    for obj in b.objects:
        name=obj.name
        record=new[name]
        for c in collections[name]:c.objects.link(obj)
        assert obj.matrix_world.is_identity and obj.parent is None and not obj.modifiers
        assert obj.type=='MESH' and len(obj.data.materials)==1 and obj.data.materials[0].name.split('.')[0]==record['finish']
        obj.data.materials[0]=bpy.data.materials[record['finish']]
        row=rows[name].copy()
        if name.endswith('nozzle guard'):row['support']='folded round guard wires on three collars, 1080'
        measure(obj,row)
        for k in ('triangles','vertices','finish','uvLayer'):assert row[k]==record[k],(name,k,row[k],record[k])
        for j in range(3):
            limits=sorted(record[k][j] for k in ('boundsMin','boundsMax'))
            assert max(abs(row[k][j]-t) for k,t in zip(('boundsMin','boundsMax'),limits))<.003,(name,j,limits)
        proof['changed'].append(name)
        proof['delta']+=row['triangles']-stock[name]['triangles']
        rows[name]=row
assert len(proof['changed'])==4 and proof['delta']==568
info['joint1080']=proof
save(src,info,rows,dst,'K01-HAB-joint83A.blend')
