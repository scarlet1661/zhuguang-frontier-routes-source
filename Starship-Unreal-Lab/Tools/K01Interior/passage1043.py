"""Mount the 66 H24 additions after checking the provenance of their supports."""
def add_passage(factory, root, parts, coll, sha, rolled=False):
    import bpy, numpy as np, json
    d=factory/'candidate-h24-passage-fittings'
    receipt=json.loads((d/'receipt.json').read_bytes())
    spec=json.loads((d/'changes-h24.json').read_bytes())
    audit=json.loads((d/'check.json').read_bytes())
    assert sha(d/'changes-h24.json')==receipt['changeListSHA256']=='af02f1e67c1a301a78a7899b24c1b63da01eef3a4716a594279f3f7be2cf029b'
    assert receipt['ticket']==spec['ticket']==audit['ticket']=='ZG-K01-HAB-H24-PASSAGE-FITTINGS'
    assert spec['baseline']==receipt['baseline'] and not spec['delete'] and not audit['fails']
    assert not receipt['installed'] and not receipt['clientVerified']
    assert audit['integrity']['shells']==115 and not audit['integrity']['problems']
    orig=spec['baseline']
    ref=root/'H08R3DHab14F18K19B22C21C22DE'
    assert sha(ref/orig['model'])==orig['modelSHA256'] and sha(ref/'changes.json')==orig['changesSHA256']
    model=d/spec['library']
    assert sha(model)==spec['librarySHA256']==receipt['librarySHA256']==audit['librarySHA256']=='b145f1d66c897938cd2f9a673621b2bcf86d7739a0883a9face1895fbb7e40c8'
    rows={p['object']:p for p in spec['changes']}
    assert len(rows)==len(spec['append'])==receipt['appendNewObjects']==66
    assert sum(p['triangles'] for p in rows.values())==5500
    with bpy.data.libraries.load(str(model),link=False) as (origin, target):
        assert set(rows)==set(spec['append'])==set(origin.objects)
        target.objects=list(rows)
    for ob in target.objects:
        assert ob.type=='MESH' and not ob.modifiers and not ob.parent and not ob.animation_data
        row=rows[ob.name]
        assert row['action']=='add' and len(ob.data.materials)==1
        mat=ob.data.materials[0]
        assert mat.name.split('.')[0]==row['finish']
        ob.data.materials[0]=bpy.data.materials[row['finish']]
        if not mat.users:bpy.data.materials.remove(mat)
        coll.objects.link(ob)
        ob.data.calc_loop_triangles()
        assert row['triangles']==len(ob.data.loop_triangles)
        p=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])*[1,-1,1]
        assert np.allclose(p.min(0),row['boundsMin'],atol=.001) and np.allclose(p.max(0),row['boundsMax'],atol=.001)
        if row['zone']=='Door foot':
            y=min(abs(p[:,1]))
            assert y>=(89.99 if p[:,0].mean()<0 else 92.99)
        # Relieve only the mating faces. The visible lip, outside faces and
        # contact positions of the associated screw heads stay unchanged.
        if 'saddle at X ' in ob.name or 'post shoe,' in ob.name:
            eps=.003
            xf=ob.matrix_world.copy()
            inv=xf.inverted()
            for vertex in ob.data.vertices:
                q=xf@vertex.co
                if 'saddle at X ' in ob.name:
                    if abs(q.z-254.5)<.001 or abs(q.z-252.4)<.001:q.z-=eps
                    if abs(abs(q.y-104)-2.5)<.001:q.y+=eps if q.y>104 else -eps
                else:
                    x0,y0,sign=(-187.21,101,1) if q.x<0 else (400.32,98,-1)
                    if abs(q.x-x0)<.001 or abs(q.x-x0+.16*sign)<.001:q.x+=sign*eps
                    if abs(abs(q.y)-y0)<.001:q.y+=eps if q.y>0 else -eps
                vertex.co=inv@q
            ob.data.update()
            p=np.array([tuple(xf@v.co) for v in ob.data.vertices])*[1,-1,1]
            row.update(assemblyAllowanceCm=eps,boundsMin=p.min(0).tolist(),boundsMax=p.max(0).tolist())
        if rolled:
            from returns1044 import dress
            dress(ob,row)
        parts.append(row)
    return dict(ticket=spec['ticket'],sha256=sha(model),count=len(rows),addedTriangles=sum(row['triangles'] for row in rows.values()),
                stockKeepOut=audit['doorClearWidth'],recipe=receipt['changeListSHA256'])

