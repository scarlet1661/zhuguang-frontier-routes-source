"""Fit the two reviewed soft goods libraries to the active build. Blender, centimetres."""
from pathlib import Path
import sys,bpy,json
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load,read,sha,measure,save
src,meta,rows=load()
assert meta['modelSHA256']=='b8784151cc0589475ed052ab33546cedf3e1a7cc5fdfbc0345dbce493a5a46a0'
dst=Path(sys.argv[-1])
assert dst.name==src.parent.name+'78A'
base=src.parent.parent/src.parent.name.split("72A73D")[0]
original=read(base/'changes.json')
byname={r['object']:r for r in original['changes']}
folder=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h22-tailored-berth'
sums=folder/'SHA256SUMS.txt'
def verify():
    checked={}
    for line in sums.read_text('utf-8-sig').splitlines():
        sig,key=line.split('  ',1)
        f=(folder/key).resolve()
        assert f.is_relative_to(folder) and f.is_file() and key not in checked and sig==sha(f),key
        checked[key]=sig
    for name in ['changes-h22-organizer.json','changes-h22-pillow.json','receipt.json','check.json','cameras.json']:
        assert name in checked,name
    return checked
signature=verify()
assert sha(sums)=='3e6a76cb3441b760768b5ac5fc6f64f3c55b392366463d08b220a01ed48e5e3d'
check=read(folder/'check.json')
assert check['pillowcaseUnchanged'] and check['baselineSHA256']==original['modelSHA256']
report=dict(manifest=sha(sums),files=len(signature),receipt=signature['receipt.json'],new=[],replaced=[],unchanged=[])
for label,count,old in [('pillow',1,1),('organizer',34,35)]:
    change=read(folder/f'changes-h22-{label}.json')
    assert change['baseline']['modelSHA256']==original['modelSHA256']
    assert not change['installed'] and not change['clientVerified'] and not change['newFinishes']
    assert check['groups'][label]['pairsByKind']['crossing']==0
    lib=folder/change['library']
    assert signature[lib.name]==change['librarySHA256']
    meshrows={r['object']:r for r in change['changes']}
    assert len(meshrows)==count and len(change['delete'])==old
    assert meshrows.keys()==set(change['append']) and not set(change['keep']).intersection(change['delete'])
    # Do not roll back any adjacent work done after the independent author baseline.
    for name in list(change['keep'])+change['delete']:
        assert name in rows and name in byname and rows[name]==byname[name],name
    report['unchanged'].extend(change['keep'])
    for name in change['delete']:
        assert name.startswith(('H18 | Berth organizer | ','H18 | Sleep | pillow insert'))
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
        del rows[name]
        report['replaced'].append(name)
    with bpy.data.libraries.load(str(lib),link=False) as (a,b):
        assert set(a.objects)==meshrows.keys()
        b.objects=list(meshrows)
    for o in b.objects:
        name=o.name
        assert name not in rows and name in meshrows and o.type=='MESH'
        bpy.context.scene.collection.objects.link(o)
        r=meshrows[name]
        assert o.matrix_world.is_identity and o.parent is None and not o.modifiers
        assert len(o.data.materials)==1 and o.data.materials[0].name.split('.')[0]==r['finish']
        o.data.materials[0]=bpy.data.materials[r['finish']]
        uv=o.data.uv_layers.active
        assert (uv.name if uv else None)==r['uvLayer'],name
        if not uv:
            # Original solid rubber recesses and graphitic book covers had no texture
            # coordinates. Project the dominant face in cm so the finish stays aligned.
            assert name.startswith(('H18 | Berth organizer | hex recess.','H18 | Berth organizer | wrap.'))
            assert r['finish'] in ('graphite','mat_0230')
            uv=o.data.uv_layers.new(name='Cabin finish',do_init=False)
            for face in o.data.polygons:
                axis=max(range(3),key=lambda i:abs(face.normal[i]))
                for idx in face.loop_indices:
                    x,y,z=o.data.vertices[o.data.loops[idx].vertex_index].co
                    uv.data[idx].uv=((y/33,z/33),(x/33,z/33),(x/33,y/33))[axis]
            report.setdefault('projected',[]).append(name)
        record=dict(object=name,action='add',zone=('Sleep' if label=='pillow' else 'Berth organizer'),
                    finish=r['finish'],support=r['contact'],purpose=r['purpose'])
        measure(o,record)
        assert all(record[k]==r[k] for k in ('triangles','vertices'))
        for k in ['boundsMin','boundsMax']:
            assert max(abs(x-y) for x,y in zip(record[k],r[k]))<.001
        rows[name]=record
        report['new'].append(name)
assert len(set(report['new']))==35
meta['berth78']=report
assert sha(sums)==report['manifest']
save(src,meta,rows,dst,'K01-HAB-berth78A.blend')
print('H22 manifest',report['files'],'input objects',len(report['replaced']),'appended',len(report['new']))
