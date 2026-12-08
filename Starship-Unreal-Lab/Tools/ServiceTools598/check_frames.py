STATES=['rear-before','rear-after','board-before','board-after']
def metrics(p):
    assert p.get('serviceTools598') and p['passed'] and p['normalEntry']
    assert p['otherAssetsUnchanged'] and p['comparisonOnly'] and p['meshesRestored'] and not p['personalSaveAccessed']
    assert len(p['parts'])==12 and len({r['id'] for r in p['parts']})==12
    assert all(r['collision']==0 and '/Inspection598/ServiceTools/Meshes/' in r['after'] for r in p['parts'])
    assert all(r['basis']['passed'] and len(r['basis']['lods'])==3 for r in p['parts'])
    assert all(s['minU']>0 and s['minV']>0 for r in p['parts'] for s in r['basis']['lods'])
    assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
    for i in (0,2):
        a,b=p['samples'][i:i+2];assert not a['after'] and b['after']
        for k in ('camera','rotation','fov','exposure','state'):assert a[k]==b[k],k
        assert a['fov']==76 and len(b['lods'])==12
