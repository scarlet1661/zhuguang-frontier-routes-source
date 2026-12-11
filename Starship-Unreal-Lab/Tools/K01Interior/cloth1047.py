"""H22 second delivery. Replace just the three authored surfaces, retain the brackets and lashing."""
import json,hashlib
from pathlib import Path
import numpy as np

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def check(d,root):
    load=lambda key:json.loads((d/key).read_bytes())
    spec=load('changes-h22.json')
    review=load('check.json')
    assert review['ticket']==spec['ticket']=='ZG-K01-HAB-H22-CLOTH-LOAD'
    assert not review['fails'] and not review['integrity']['problems']
    assert not spec['installed'] and not spec['finishesNotInBaselineFile']
    assert spec['library']=='K01-HAB-H22-cloth.blend'
    assert digest(d/spec['library'])==spec['librarySHA256']==review['librarySHA256']
    baseline=spec['baseline']
    ref=root/'H08R3DHab14F18K19B22C21C22DEF23D'
    assert digest(ref/baseline['model'])==baseline['modelSHA256']
    assert digest(ref/'changes.json')==baseline['changesSHA256']
    assert len(spec['delete'])==3 and len(spec['changes'])==len(spec['append'])==5
    assert set(spec['weights'])=={'curtain','cushion','backrest'}
    for w in spec['weights'].values():
        f=d/w['file']
        assert f.resolve().parent==(d/'weights').resolve()
        with np.load(f,allow_pickle=False) as arrays:
            assert set(w['arrays']).issubset(arrays.files)
            assert arrays['position'].shape==(w['vertices'],3)
            for k in w['arrays']:assert np.isfinite(arrays[k]).all()
    return spec

def append(d,root,parts,kept,coll,fit=False,refine=False,allowance=.032,relax=False):
    import bpy
    spec=check(d,root)
    manifest=d/'SHA256SUMS.txt'
    assert digest(manifest)=='17fa9ab6c92265feae897dd5cb2a5af078343130bb6d241e5c973f6e18561bb9'
    for line in manifest.read_text(encoding='utf8').splitlines():
        expected,name=line.split('  ',1)
        assert (d/name).resolve().is_relative_to(d.resolve()) and digest(d/name)==expected
    receipt=json.loads((d/'receipt.json').read_bytes())
    assert digest(d/'changes-h22.json')==receipt['changeListSHA256']
    assert receipt['ticket']==spec['ticket'] and receipt['librarySHA256']==spec['librarySHA256']
    assert not receipt['installed'] and not receipt['clientVerified']
    inventory={a['object']:a for a in parts[:kept]}
    for old in spec['delete']:
        r=inventory[old['object']]
        assert r['triangles']==old['triangles'] and r['finish']==old['finish']
        bpy.data.objects.remove(bpy.data.objects[r['object']],do_unlink=True)
        parts.remove(r)
    entries={r['object']:r for r in spec['changes']}
    with bpy.data.libraries.load(str(d/spec['library']),link=False) as (src,dst):
        assert set(src.objects)==set(spec['append'])==set(entries)
        dst.objects=spec['append']
    for ob in dst.objects:
        row=entries[ob.name]
        assert ob.type=='MESH' and not ob.parent and not ob.modifiers and not ob.animation_data
        m=ob.data
        m.calc_loop_triangles()
        assert len(m.loop_triangles)==row['triangles'] and len(m.vertices)==row['vertices']
        assert len(m.materials)==1 and m.materials[0].name.split('.')[0]==row['finish']
        assert m.uv_layers.active.name==row['uvLayer'] and row['action']=='add'
        m.materials[0]=bpy.data.materials[row['finish']]
        coll.objects.link(ob)
        pts=np.array([tuple(ob.matrix_world@v.co) for v in m.vertices])*[1,-1,1]
        assert np.allclose(pts.min(0),row['boundsMin'],atol=.001) and np.allclose(pts.max(0),row['boundsMax'],atol=.001)
        if refine and 'overlocked selvedges' in ob.name:
            # The knot is a thread. Keep the two inner anchors on the cut edge.
            inv=ob.matrix_world.inverted()
            assert len(m.vertices)%12==0
            for start in range(0,len(m.vertices),6):
                ring=[ob.matrix_world@m.vertices[start+i].co for i in range(6)]
                centre=.5*(ring[0]+ring[5])
                axis=ring[0]-ring[5]
                sign=1 if centre.y>256 else -1
                width=abs(ring[2].y-centre.y)
                assert .23<width<.35
                # Reduce the original mm-scale relief; give all rings consistent
                # developed UV width so the sidewall does not sample a single texel.
                rib=max(0,min(1,(width/.34-.72)/.28))
                for i,(u,v) in enumerate([(0,.5),(.34,.5),(1,.22),(1,-.22),(.34,-.5),(0,-.5)]):
                    if i in (0,5):continue
                    pt=centre+axis*(v*(.91+.043*rib))
                    pt.y+=sign*u*(.286+.016*rib)
                    m.vertices[start+i].co=inv@pt
            uv=m.uv_layers.active
            for loop in m.loops:
                t=uv.data[loop.index].uv
                t.x=(0 if t.x<.5 else 1)+(1 if t.x<.5 else -1)*[.009,.006,.001,.001,.006,.009][loop.vertex_index%6]
            row['threadReliefMm']=.16
        if fit and row['zone']=='Rail towel':
            # The measured hanger reaches 1.600 cm, and the binding runs between
            # samples of the curved centreline. Move both plies and binding together.
            inv=ob.matrix_world.inverted()
            for v in m.vertices:
                p=ob.matrix_world@v.co
                t=max(0.,min(1.,(p.z-86.5)/4.5))
                shift=allowance*t*t*(3-2*t)
                radius=max(.001,((p.x-27.)**2+(p.z-91.)**2)**.5)
                p.x+=shift*(p.x-27.)/radius
                p.z+=shift*(p.z-91.)/radius
                v.co=inv@p
            m.update()
            if relax:
                from drape1048 import drape
                row['lay']=drape(ob)
            pts=np.array([tuple(ob.matrix_world@v.co) for v in m.vertices])*[1,-1,1]
            row.update(boundsMin=pts.min(0).tolist(),boundsMax=pts.max(0).tolist(),sleeveOffsetCm=allowance)
        parts.append(row)
    for k in ('cushion','curtain'):
        w=spec['weights'][k]
        ob=bpy.data.objects[w['target']]
        pts=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])*[1,-1,1]
        with np.load(d/w['file'],allow_pickle=False) as a:
            assert np.max(np.abs(pts-a['position']))<.002
    return dict(library=spec['librarySHA256'],ticket=spec['ticket'],delta=spec['triangles'],
                deleted=[p['object'] for p in spec['delete']],count=len(entries),
                weights={k:digest(d/w['file']) for k,w in spec['weights'].items()})

