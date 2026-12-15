"""Fit of the enamel in ship cm. Bound the stroke separately from the graphic and the camera."""
from isolate import *
import math, numpy as np
sys.path.insert(0,str(HERE.parent/'K01FacetedShell828'))
from review_model import fbx,tri_data

def check(tag,run,base='dock62'):
    selected=OUT/(tag+'-fixture')/'selection'
    state=OUT/'tests'/run
    meta=load(state/'start.json')
    assert load(state/'end.json')['exit']==0
    mount='WayfarerCandidate/Content/Vessels/K01/interior-habitat.json'
    from return_light import relight
    cooked=relight(ROOT,load(selected.parent/'inputs.json')['returnLight'])
    assert meta['mounts'][mount]==hashlib.sha256(cooked).hexdigest()
    config=json.loads(cooked)
    assert config['modules']==load(ROOT/mount)['modules']
    assert meta['programme']==load(selected.parent/'inputs.json')['gameSourceHash']
    if any('pakchunk989-' in k for k in meta['mounts']):
        receipt=load(OUT/'sill/receipt.json')
        p=OUT/'sill/SM_SillOuter.fbx'
        assert all(meta['mounts']['WayfarerCandidate/Content/Paks/'+k]==d for k,d in receipt['files'].items())
        assert digest(p)==receipt['source']
        panel=fbx.batch_models(p,{'SM_SillOuter'})['SM_SillOuter']
        v=panel['V']*[100.,-100.,100.]
        tol=1.e-4
        assert max(abs(np.concatenate([v.min(0),v.max(0)])-np.array(receipt['bounds'])))<tol
        shift=v+[0,362.7,257.95]
        assert abs(shift[:,0]).max()<46.01 and abs(shift[:,1].min()-362.7)<tol
        assert shift[:,1].max()<363.13 and shift[:,2].min()>252.14
        assert 'FVector(0.0,362.7,257.95)' in (selected/'WayfarerFreightArt.h').read_text('utf-8-sig')
        code=(selected/'WayfarerCabinPresentation.cpp').read_text('utf-8-sig')
        assert 'C->GetRelativeRotation().IsNearlyZero(.001)' in code
        assert code.count(receipt['asset'])==2 and 'FRotator(0.,12.582936' not in code
    else:
        p=LAB/'SourceData/FreightArt132/signage/fbx/SIGN_Airlock.fbx'
        panel=fbx.batch_models(p,{'SIGN_Airlock'})['SIGN_Airlock']
        verts=panel['V']*[100.,-100.,100.]
        yaw=math.radians(12.582936)
        c,s=math.cos(yaw),math.sin(yaw)
        shift=verts@np.array([[c,s,0],[-s,c,0],[0,0,1]])+[0,363.38003,257.95]
        assert abs(shift[:,0]).max()<46.01 and 362.6999<=shift[:,1].min()<362.7001
        assert shift[:,1].max()<363.05 and shift[:,2].min()>252.14
        assert 'FVector(0.0,363.38003,257.95)' in (selected/'WayfarerFreightArt.h').read_text('utf-8-sig')
        assert 'C->SetRelativeRotation(FRotator(0.,12.582936,0.))' in (selected/'WayfarerCabinPresentation.cpp').read_text('utf-8-sig')
    a=LAB/'SourceData/FBX/batch_005.fbx'
    original=fbx.batch_models(a,{'part_01127'})['part_01127']
    # The receiving pocket cuts inside y=347.65. Fit only to the surviving outer triangle.
    faces=np.round(original['V'][tri_data(original)[0]]*[100,-100,100],4)
    lintel,=[v for v in faces if np.max(v[:,1])>416]
    points=np.array([(x,y,276.-(x+112.)*135./4592.-(y-335.)*19./82.) for y,u in [(358.8,47.43),(359.17,47.8),(362.33,47.8),(362.7,47.43)] for x in [-u,u]])
    w=np.column_stack((points[:,:2],np.ones(len(points))))@np.linalg.inv(np.column_stack((lintel[:,:2],np.ones(3))))
    assert min(w.flat)>0 and np.max(abs(points-w@lintel))<.0001
    revised='WayfarerCandidate/Content/Paks/pakchunk978-Windows.pak' in meta['mounts']
    if revised:
        import coaming
        active=load(OUT/'pocket-current.json')
        g=load(OUT/active['key']/'receipt.json')
        assert g['inputs']==coaming.identity()
        assert all(meta['mounts']['WayfarerCandidate/Content/Paks/'+n]==h for n,h in g['files'].items())
        raw,plan,stats=coaming.packet()
        assert hashlib.sha256(raw).hexdigest()==g['glb'] and plan==g['assets']
        assert stats==g['interfaces'] and stats['maxSeamErrorCm']<.0001
        assert 'if(Exterior || (HasBunkDoors' in code and 'Good&=!C->IsVisible()' in code
        stem=(selected/'WayfarerKestrelHelm.cpp').read_text('utf-8-sig')
        assert 'SeatOuterPlate(' not in stem and '/Game/FirstHaulDoorway/SM_AirlockPocket.SM_AirlockPocket' in stem
    leaves=[m for m in config['modules']if m.get('movesWith')in ('n01115','n01127')]
    assert len(leaves)==4
    # The leaves translate in X; support and pressure plate are outboard.
    gap=points[:,1].min()-max(m['bounds'][1][1]for m in leaves)
    assert gap>17.5
    def words(directory):
        m=load(directory/'order.json')
        return {k:load(directory/('state-%03d.json'%m[k]['id']))['words'][:3] for k in ('back','from-table','cross','threshold','landing','step','return','way-in')}
    old=words(state.parent/base); after=words(state)
    report=dict(old=old,live=after,source=digest(p),expectedPlateBounds=[shift.min(0).tolist(),shift.max(0).tolist()],
        lowerBoundYcm=gap,outerTriangle=lintel.tolist(),contactErrorMaxCm=np.max(abs(points-w@lintel)),
        note='Authored geometry + mounted bounds. Camera proof separately in dock and exit views. No claim of a physical touch test.')
    if revised:
        report=dict(old=old,live=after,pocket=stats,headerVisible=False,
            retiredSource=digest(p),note='Signed H24 jamb, external sign is retired. Camera proof separately.')
        assert stats['fullSweepClearanceCm']>1.34
    print('outer pocket sweep cm' if revised else 'clearance lower bound',
          stats['fullSweepClearanceCm'] if revised else gap,after)
    for k in ('cross','threshold','landing','step'):
        assert '沿舷梯下船' in after[k] and '入座驾驶' not in after[k] and '登船' not in after[k]
    assert '登船' in after['return'] and '入座驾驶' in after['way-in']
    store(state/'sill-proof.json', report)
if __name__=='__main__':check(*sys.argv[1:])
