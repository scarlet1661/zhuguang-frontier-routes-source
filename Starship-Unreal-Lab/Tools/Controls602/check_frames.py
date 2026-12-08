STATES=['right-before','right-after','centre-before','centre-after','left-before','left-after']
def metrics(p):
    assert p.get('controls602') and p['passed'] and p['normalEntry']
    assert p['seated'] and p['screens']['passed'] and p['screens']['count']==8
    assert p['otherAssetsUnchanged'] and p['comparisonOnly'] and p['meshesRestored'] and not p['personalSaveAccessed']
    assert len(p['parts'])==16 and len({r['id'] for r in p['parts']})==16
    assert all(r['collision']==0 and '/Inspection602/Controls/Meshes/' in r['after'] for r in p['parts'])
    assert all(r['basis']['passed'] and len(r['basis']['lods'])==3 for r in p['parts'])
    assert all(s['minU']>0 and s['minV']>0 for r in p['parts'] for s in r['basis']['lods'])
    assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
    for i in (0,2,4):
        a,b=p['samples'][i:i+2];assert not a['after'] and b['after']
        for k in ('camera','rotation','fov','exposure','state'):assert a[k]==b[k],k
        assert a['fov']==76 and len(b['lods'])==16
