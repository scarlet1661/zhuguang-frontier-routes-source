STATES=['stern-rear-before','stern-rear-after']

def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['sternSurface'] and not p['personalSaveAccessed']
    assert p['candidateRestored'] and p['sessionUnchanged'] and p['collisionUnchanged']
    assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
    a,b=p['samples'];assert not a['candidate'] and b['candidate']
    for key in ('camera','rotation','fov','external','exposure','state'):assert a[key]==b[key],key
    assert a['external'] and a['fov']==64 and len(a['parts'])==len(b['parts'])==1
    x,y=a['parts'][0],b['parts'][0]
    assert x['mesh']=='/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484.part_02484'
    assert y['mesh']=='/Game/Wayfarer/Inspection577/K01Stern/Meshes/part_02484.part_02484'
    assert len(x['materials'])==5 and y['materials'][:5]==x['materials']
    assert y['materials'][5]=='/Game/Wayfarer/Inspection577/K01Stern/Materials/MI_K01Stern.MI_K01Stern'
    assert x['transform']==y['transform'] and x['collision']==y['collision']==0 and x['overrides']==y['overrides']==0
    assert len(a['frameDeltasMs'])==len(b['frameDeltasMs'])==30
