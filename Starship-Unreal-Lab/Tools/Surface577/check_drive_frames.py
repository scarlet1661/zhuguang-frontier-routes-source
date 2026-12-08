STATES=['drive-rear-before','drive-rear-after']

def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['driveMaterials'] and not p['personalSaveAccessed']
    assert p['candidateRestored'] and p['sessionUnchanged'] and p['collisionUnchanged']
    assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
    a,b=p['samples'];assert not a['candidate'] and b['candidate']
    for key in ('camera','rotation','fov','external','exposure','state'):assert a[key]==b[key],key
    assert a['external'] and a['fov']==64 and len(a['parts'])==len(b['parts'])==2
    for pid,x,y in zip(('part_02511','part_02512'),a['parts'],b['parts']):
        assert x['mesh']=='/Game/Wayfarer/Meshes/batch_013_'+pid+'.batch_013_'+pid
        assert y['mesh']=='/Game/Wayfarer/Inspection577/K01DriveMaterials/Meshes/'+pid+'.'+pid
        assert x['materials']==['/Game/Wayfarer/Materials/Instances/MI_mat_'+s+'.MI_mat_'+s for s in ('0240','0238','0243')]
        assert y['materials']==['/Game/Wayfarer/Inspection577/K01DriveMaterials/Materials/MI_K01Drive'+s+'.MI_K01Drive'+s for s in ('Coat','Trim','Heat')]
        assert x['transform']==y['transform'] and x['collision']==y['collision']==0 and x['overrides']==y['overrides']==0
    assert len(a['frameDeltasMs'])==len(b['frameDeltasMs'])==30
