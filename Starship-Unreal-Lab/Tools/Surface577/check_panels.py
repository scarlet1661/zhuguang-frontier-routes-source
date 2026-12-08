STATES=['panels-oblique-before','panels-oblique-after','panels-rear-before','panels-rear-after']
BEFORE='/Game/Exterior417/Meshes/batch_013_part_02484.batch_013_part_02484'
AFTER='/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484.part_02484'

def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['largePanels'] and not p['personalSaveAccessed']
    assert p['candidateRestored'] and p['sessionUnchanged'] and p['collisionUnchanged']
    assert len(p['materials'])==5 and p['materials'][4]=='/Game/Exterior417/Materials/MI_K01StarboardHullFore.MI_K01StarboardHullFore'
    assert [s['file'] for s in p['samples']]==[n+'.png' for n in STATES]
    for a,b in (p['samples'][:2],p['samples'][2:]):
        assert not a['candidate'] and b['candidate'] and a['mesh']==BEFORE and b['mesh']==AFTER
        for k in ('camera','rotation','fov','exposure','state','external','transform','collision','overrides'):assert a[k]==b[k],k
        assert a['external'] and a['collision']==0 and a['overrides']==0
        assert len(a['frameDeltasMs'])==len(b['frameDeltasMs'])==30
