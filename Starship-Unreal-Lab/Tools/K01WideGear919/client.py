"""Capture two continuous whole-ship views of the unchanged MAIN918 mechanism."""
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01FourGear918 import client as gear
art,game=gear.art,gear.game
OUT=art.EVIDENCE/HERE.name
SOURCE=gear.OUT/'observer'
VIEWS=('fore','aft')
SCOUT=(0,42,60,81,92)

def build():
    pins=game.read(SOURCE/'build.json')['sourceHashes']
    owner=gear.base.lamp.basis.observe.OWNER
    audit=SOURCE/Path(owner).name
    mechanism=SOURCE/'WayfarerMechanisms.cpp'
    assert game.digest(audit)==pins[owner] and game.digest(mechanism)==pins['WayfarerRuntime/Private/WayfarerMechanisms.cpp']
    feed=audit.read_text('utf8')
    a=feed.index('        constexpr bool Calibrate=')
    b=feed.index('        Pilot.Camera->bUsePawnControlRotation',a)
    feed=feed[:a]+(HERE/'cameras.inl').read_text('utf8')+'\n'+feed[b:]
    feed=feed.replace('ViewId!=3 || Frame==0 ? 20 : 5','Scout || Frame==0 ? 20 : 5')
    a=feed.index('            const TCHAR* Labels[]={TEXT("fore-port")')
    b=feed.index('{"dockedAt"',a)
    feed=feed[:a]+'''            Name=FString::Printf(TEXT("%s-%03d.png"),ViewId==0?TEXT("fore"):TEXT("aft"),Frame);
            Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()},{"rotation",ActualAngle.ToString()},
                {"fov",Pilot.Camera->FieldOfView},{"exposure",Exposure},{"landing",LandingSample},
                {"inspectionLiftCm",Raise},{"meshParts",Meshes},
                '''+feed[b:]
    feed=feed.replace('Lamp->DestroyComponent(); Front->DestroyComponent(); Bay->DestroyComponent();',
       'for(auto& Light:GearLights)if(Light.IsValid())Light->DestroyComponent();\n            R.Stations->SetFlightPose(G.NavigationPosition(),G.NavigationRotation());')
    with art.background_scope(OUT,task='Build capture-only whole-ship cameras over the verified MAIN918 rig'):
        gear.base.lamp.build_observer(feed,OUT/'observer',mechanism)

def capture(mode,take,front,aft):
    assert mode in ('scout','film')
    rows=[tuple(map(float,c.split(','))) for c in (front,aft)]
    rating=720 if mode=='scout' else 1080
    for name,c in zip(('FRONT','AFT'),rows):
        assert len(c)==7
        os.environ['WF_GEAR919_'+name]='X=%f Y=%f Z=%f'%c[:3]
        os.environ['WF_GEAR919_'+name+'_AIM']='X=%f Y=%f Z=%f'%c[3:6]
        os.environ['WF_GEAR919_'+name+'_FOV']=str(c[6])
    os.environ['WF_GEAR919_PASS']=mode
    build=game.read(OUT/'observer/build.json')
    binary=OUT/'observer'/build['binary']
    assets=gear.mount(gear.OUT)
    playable=game.read(gear.OUT/'playable.json')
    assert game.digest(assets/'files.json')==playable['bundleSha256'] and game.digest(binary)==build['sha256']
    shots=Path(game.read(gear.OUT/'result-1080.json')['directory'])
    original=game.read(shots/'phase-110.json')['presentationMetrics']['samples']
    ref=[s for s in original if s['file'].startswith('aft-starboard-')]
    assert len(ref)==101
    frames=SCOUT if mode=='scout' else range(93)
    files=[f'{v}-{i:03}.png' for v in VIEWS for i in frames]
    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        samples=metrics['samples'];assert [s['file'] for s in samples]==files
        for j,s in enumerate(samples):
            view,frame=s['file'].removesuffix('.png').split('-')
            which=max(0,int(frame)-42);r=ref[which]
            # Compare the visible, moving meshes in ship space to the already
            # accepted cycle; the hangar presentation frame is the only moving reference.
            for k,row in r['meshParts'].items():
                if k.startswith('BayGear'):assert s['meshParts'][k]==row,(s['file'],k)
            assert abs(s['landing']-r['landing'])<1e-5 and s['vpHeight']==rating
            if view=='aft':
                front_sample=samples[j-len(frames)]
                assert front_sample['inspectionLiftCm']==s['inspectionLiftCm'] and front_sample['landing']==s['landing']
    folder=OUT/'shipping'/take/mode
    spec=dict(mode=mode,cameras=rows,sourceBundle=playable['bundleSha256'],captureBinary=build['sha256'])
    folder.mkdir(parents=True,exist_ok=True)
    recipe=folder/'settings.json'
    if recipe.exists():assert game.read(recipe)==json.loads(json.dumps(spec))
    else:game.write(recipe,spec)
    if not (folder/'phase-110.json').exists():
        with art.background_scope(OUT,task='Whole K01: low front and aft underside retraction in packaged Shipping'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                     height=rating,fixed_step=True,expected_images=files,distribution_check=verify,
                     shipping_symbols=Path(playable['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json');verify(report['presentationMetrics'])
    assert report['passed'] and report['actualPackagedClient'] and not report['personalSaveAccessed']
    game.write(folder/'result.json',dict(frames=len(files),directory=str(folder),**spec))

if __name__=='__main__':
    gear.base.setup()
    if sys.argv[1]=='build':build()
    else:capture(*sys.argv[1:])
