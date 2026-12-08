"""Build the selected port-side service station over the exact MAIN929 isolated stack."""
from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01AftWell929.client import keel
from K01Attitude926 import client as attitude
gear,game,art=keel.gear,keel.game,keel.art
OUT=art.EVIDENCE/HERE.name
BASE=art.EVIDENCE/'K01AftWell929'
OBS=OUT/'observer-final'
OLD=game.read(BASE/'playable.json')
def stage():
    base=gear.mount(BASE)
    assert game.digest(base/'files.json')==OLD['bundleSha256']
    parts=game.read(OUT/'model/manifest.json')['parts']
    source=art.EVIDENCE/'K01Port18Study'
    selected=game.read(source/'selected-assets.json');layer=selected['overlay']+'.ucas'
    assert game.read(base/'files.json')[layer]==game.read(Path(selected['directory'])/'mounted/files.json')[layer]
    with art.background_scope(OUT,task='Import, reopen and cook the left-side service station over MAIN929'):
        gear.base.client.stage_rows(parts,OUT/'model',OUT,base,'z'*93+'K01Service930_92_P',canopy=True)
def build():
    lamp=gear.base.lamp
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    hashes=game.read(attitude.OBS/'build.json')['sourceHashes'].copy()
    pins['WayfarerRuntime/Private/WayfarerMechanisms.cpp']=gear.OUT/'observer/WayfarerMechanisms.cpp'
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for key,h in hashes.items():
        for folder in (attitude.fade.prior.OBS,attitude.fade.aft.OBS,attitude.fade.OBS,attitude.OBS):
            p=folder/Path(key).name
            if p.is_file():pins[key]=p
        assert game.digest(pins.get(key,src/key))==h,key
    def edit(name,fn):
        k=next(k for k in hashes if k.endswith('/'+name))
        t=fn(pins.get(k,src/k).read_text('utf8'));out=OBS/name
        out.write_bytes(t.encode('utf8'));pins[k]=out;hashes[k]=game.digest(out)
    OBS.mkdir(parents=True,exist_ok=True)
    add=attitude.once
    edit('WayfarerMechanisms.h',lambda t:add(t,'    virtual void Tick(','''    void InspectService(float Time);
    double InspectServiceOperator(bool Show);
    bool InspectServiceStand(double Radius,double HalfHeight) const;
    float ServiceClock=-1.f;
    virtual void Tick('''))
    def mechanism(t):
        t=add(t,'AWayfarerMechanisms::AWayfarerMechanisms()', (HERE/'service.inl').read_text('utf8')+(HERE/'operator.inl').read_text('utf8')+'\nAWayfarerMechanisms::AWayfarerMechanisms()')
        t=add(t,'    BayGear::Install(this,Nodes,Actors);','    BayGear::Install(this,Nodes,Actors);\n    PortService::Install(this,Nodes);InspectService(0);')
        return add(t,'    if(!Ready||Dt<0||!FMath::IsFinite(Dt))return;', '''    if(!Ready||Dt<0||!FMath::IsFinite(Dt))return;
    if (ServiceClock>=0.f) {
        if (!Docked || !Landed) { InspectService(0); ServiceClock=-1.f; }
        else { ServiceClock+=Dt; InspectService(ServiceClock);
               if(ServiceClock>=18.f)ServiceClock=-1.f; }
    }
    if(Docked && Landed && GetWorld()->GetFirstPlayerController() &&
       GetWorld()->GetFirstPlayerController()->WasInputKeyJustPressed(EKeys::F9) && ServiceClock<0.f) ServiceClock=0;''')
    edit('WayfarerMechanisms.cpp',mechanism)
    audit=lamp.basis.observe.OWNER
    wide=(keel.wide.OUT/'observer'/Path(audit).name).read_text('utf8')
    def capture_code(t):
        mark='TEXT("WayfarerDistribution725")'
        a=wide.rfind('    if',0,wide.index(mark));b=wide.index('        static const bool RevisedJoint=',a)
        lights=wide[wide.index('        static TArray<TWeakObjectPtr<USpotLightComponent>> GearLights;'):wide.index('        R.Stations->SetFlightPose')]
        intro=wide[a:b];new=intro+lights+(HERE/'shots.inl').read_text('utf8')+'\n'
        idx=t.index(mark);a=t.rfind('    if',0,idx);b=t.rfind('    if',0,t.index(mark,idx+len(mark)))
        return t[:a]+new+t[b:]
    edit(Path(audit).name,capture_code)
    if not (OBS/'build.json').exists() or game.read(OBS/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(OUT,task='Build service ladder mechanism into the isolated Shipping binary'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(OBS,809,isolated_sources=pins)
    assert game.read(OBS/'build.json')['sourceHashes']==hashes
def capture():
    bundle=gear.mount(OUT);binary=OBS/game.read(OBS/'build.json')['binary']
    folder=OUT/'shipping'/game.digest(binary)[:12]/bundle.parent.name/'1080'
    counts={'service':217,'detail':85,'grip':16,'hands':16}
    files=[f'{key}-{i:03}.png' for key,count in counts.items() for i in range(count)]
    def validate(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        samples=m['samples'];assert [x['file'] for x in samples]==files
        base=game.read(Path(game.read(BASE/'result-1080.json')['directory'])/'phase-110.json')['presentationMetrics']['samples'][0]
        for s in samples:
            keys=['exposure','vpHeight','vpWidth']
            if s['file'].startswith(('service-','grip-')):keys+=['camera','rotation','fov']
            elif s['file'].startswith('detail-'):keys+=['camera']
            for key in keys:assert s[key]==base[key],(key,s[key],base[key])
            assert s['found']==22
            if s['file'].startswith(('grip-','hands-')):assert 0<=s['palmErrorCm']<.1,s
        assert all(s['platformSupport'] for s in samples if 5<=s['seconds']<=12)
    if not (folder/'captures.json').exists():
        with art.background_scope(OUT,task='Film deployment, lid opening and cartridge exchange at the locked left-side camera'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=bundle,seed=art.SEED,base_version=821,height=1080,fixed_step=True,expected_images=files,distribution_check=validate,shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json');assert report['actualPackagedClient'] and not report['personalSaveAccessed']
    validate(report['presentationMetrics']);game.write(OUT/'result.json',dict(directory=str(folder),frames=len(files),binary=game.digest(binary),bundle=bundle.parent.name))
def playable():
    binary=OBS/game.read(OBS/'build.json')['binary'];pack=gear.mount(OUT)
    assert game.read(OUT/'result.json')['binary']==game.digest(binary)
    art.prepare_playable(binary,output=OUT,build_name='K01-Service930-'+game.digest(binary)[:12],release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    p=game.read(OUT/'playable.json');launcher=Path(p['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(OLD['launcher'],launcher)
    game.write(OUT/'playable.json',dict(p,launcher=str(launcher),launcherSha256=game.digest(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:dict(stage=stage,build=build,capture=capture,playable=playable)[op]()

