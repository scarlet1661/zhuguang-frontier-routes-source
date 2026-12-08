STATES=['service-before','service-after','walk-before','walk-after']
def metrics(p):
    assert p.get('workbay589') and p['passed'] and p['normalEntry']
    assert p['otherAssetsUnchanged'] and p['comparisonOnly'] and p['meshesRestored'] and not p['personalSaveAccessed']
    assert len(p['parts'])==21 and len({r['id'] for r in p['parts']})==21
    assert all(r['collision']==0 and '/Inspection589/Workbay/Meshes/' in r['after'] for r in p['parts'])
    assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
    for i in (0,2):
        a,b=p['samples'][i:i+2];assert not a['after'] and b['after']
        for k in ('camera','rotation','fov','exposure','state'):assert a[k]==b[k],k
        assert a['fov']==76 and len(b['lods'])==21
