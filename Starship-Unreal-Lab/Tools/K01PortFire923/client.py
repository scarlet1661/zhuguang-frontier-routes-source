"""Connect the frozen ten-port layout to local manual flight in a private Shipping build."""
from pathlib import Path
import os
import re
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Port18Study import client as base

art,game,gear=base.art,base.game,base.gear
OUT=art.EVIDENCE/HERE.name
OBS=OUT/'observer'
OLD=game.read(base.OUT/'playable.json')
DIRECTIONS=('up','down','left','right')

def once(text, token, replacement):
    if text.count(token)!=1:
        raise ValueError((token,text.count(token)))
    return text.replace(token,replacement)

def sources():
    lamp=gear.base.lamp
    audit=lamp.basis.observe.OWNER
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    pins={key:art.LAB/value for key,value in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    pins[audit]=base.wide.OUT/'observer'/Path(audit).name
    pins['WayfarerRuntime/Private/WayfarerMechanisms.cpp']=gear.OUT/'observer/WayfarerMechanisms.cpp'
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    hashes=game.read(base.wide.OUT/'observer/build.json')['sourceHashes'].copy()
    assert all(game.digest(pins.get(k,src/k))==h for k,h in hashes.items())
    OBS.mkdir(parents=True,exist_ok=True)
    def edit(filename, transform):
        key=next(k for k in hashes if k.endswith('/'+filename))
        target=OBS/filename
        target.write_bytes(transform(pins.get(key,src/key).read_text('utf8')).encode('utf8'))
        pins[key]=target
        hashes[key]=game.digest(target)
    def add_arg(t, method, h):
        return re.subn(r'('+method+r'\([^)]*float Vertical'+('=0' if h else '')+r')\)',r'\1,float Lateral'+('=0' if h else '')+')',t,count=1)
    def arg(t,m,h):
        t,n=add_arg(t,m,h)
        assert n==1,m
        return t
    for owner,method in [('WayfarerFlight','Tick'),('WayfarerGameplay','TickNavigation'),('WayfarerGameRuntime','Simulate')]:
        def header(t,method=method,owner=owner):
            t=arg(t,method,True)
            if owner=='WayfarerFlight':
                t=once(t,'    float MainDriveOrder','    FVector2f ManeuverOrder=FVector2f::ZeroVector;\n    float MainDriveOrder')
            if owner=='WayfarerGameRuntime':
                t=once(t,'    void Simulate(','    FVector2f TranslationKeys(TFunctionRef<bool(const FKey&)> IsDown) const;\n    void Simulate(')
                t=once(t,'class FWayfarerVesselBinding;','struct FKey;\nclass FWayfarerVesselBinding;')
            return t
        edit(owner+'.h',header)
    def flight(t):
        t=arg(t,'FWayfarerFlight::Tick',False)
        t=once(t,'    MainDriveOrder=0;\n    if(State.StellarTransfer','    ManeuverOrder=FVector2f::ZeroVector;\n    MainDriveOrder=0;\n    if(State.StellarTransfer')
        assert t.count('Manual.SizeSquared()>0||Vertical!=0')==2
        t=t.replace('Manual.SizeSquared()>0||Vertical!=0','Manual.SizeSquared()>0||Vertical!=0||Lateral!=0')
        old='const auto Proposed=State.Position+AdvanceLocalDrive(Throttle,Delta)+FVector3f(0,AtHelm?FMath::Clamp(Vertical,-1.f,1.f)*20.f*Delta:0,0);'
        t=once(t,old,'''const FVector2f Order=AtHelm ? FVector2f(FMath::Clamp(Lateral,-1.f,1.f),FMath::Clamp(Vertical,-1.f,1.f)) : FVector2f::ZeroVector;
        const FVector3f Right(FMath::Cos(State.Yaw),0.f,-FMath::Sin(State.Yaw));
        const auto Proposed=State.Position+AdvanceLocalDrive(Throttle,Delta)+Delta*(Right*(Order.X*12.f)+FVector3f(0,Order.Y*20.f,0));''')
        return once(t,'{State=Candidate;if(!State.Position.Equals','{State=Candidate;ManeuverOrder=Order;if(!State.Position.Equals')
    edit('WayfarerFlight.cpp',flight)
    def gameplay(t):
        t=arg(t,'FWayfarerGameplay::TickNavigation',False)
        t=once(t,'{BoardingStowedForNavigation=BoardingStowed;','{Flight.ManeuverOrder=FVector2f::ZeroVector;BoardingStowedForNavigation=BoardingStowed;')
        return once(t,'Manual,External||Seated,Vertical);','Manual,External||Seated,Vertical,Lateral);')
    edit('WayfarerGameplay.cpp',gameplay)
    def runtime(t):
        t=arg(t,'AWayfarerGameRuntime::Simulate',False)
        t=once(t,'Game->TickNavigation(.02f,VesselStowed(),Manual,Vertical);','Game->TickNavigation(.02f,VesselStowed(),Manual,Vertical,Lateral);')
        t=once(t,'if(NavigationReady)FixedClock+=Delta;else FixedClock=0;','if(NavigationReady)FixedClock+=Delta;else {FixedClock=0;Game->Flight.ManeuverOrder=FVector2f::ZeroVector;}')
        start=t.index('    float Vertical=0;if(Player&&Game')
        end=t.index(';if(PursuitPractice.IsSet())return;',start)
        t=t[:start]+'''    FVector2f Input=FVector2f::ZeroVector;
    if(Player) if(auto* PC=Cast<APlayerController>(Player->GetController()))
        Input=TranslationKeys([PC](const FKey& Key){return PC->IsInputKeyDown(Key);});
    Simulate(Delta,Manual,Input.Y,Input.X)'''+t[end:]
        return once(t,'void AWayfarerGameRuntime::Tick(float Delta)', '''FVector2f AWayfarerGameRuntime::TranslationKeys(TFunctionRef<bool(const FKey&)> IsDown) const
{
    if (!PursuitPractice.IsSet() && (!Game || Game->Blocked() || !Game->Panel.IsEmpty() || !(Game->External || Game->Seated)))
        return FVector2f::ZeroVector;
    const bool CanStrafe=!PursuitPractice.IsSet() && (!VesselBinding || !VesselBinding->IsC03());
    return FVector2f(CanStrafe ? int(IsDown(EKeys::Right))-int(IsDown(EKeys::Left)) : 0,
        int(IsDown(EKeys::SpaceBar))-int(IsDown(EKeys::LeftControl)));
}
void AWayfarerGameRuntime::Tick(float Delta)''')
    edit('WayfarerGameRuntime.cpp',runtime)
    edit('WayfarerFlightVisuals.h',lambda t:once(t,'    void InitializeDrivePlumes(','''    void ManeuverJets(FVector Eye,double Clock,FVector2f Order,bool Prepare=false);
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ManeuverMeshes;
    void InitializeDrivePlumes('''))
    ports=game.read(base.OUT/'client-model-r1/stations.json')
    assert len(ports)==10 and game.digest(gear.mount(base.OUT)/'files.json')==OLD['bundleSha256']
    vec=lambda v:'FVector('+','.join(f'{n:.6f}' for n in v)+')'
    rows=',\n        '.join('{TEXT("'+p['name']+'"),'+vec(p['exit'])+','+vec(p['axis'])+'}' for p in ports)
    def visuals(t):
        t=once(t,'void AWayfarerFlightVisuals::Update(',once((HERE/'jets.inl').read_text('utf8'),'@OUTLETS@',rows)+'\nvoid AWayfarerFlightVisuals::Update(')
        t=once(t,'    if(!WorldReferenceAttempted){','''    const bool ManualJets=Clear && !R.VesselPlayerRoot.IsValid() && !R.Game->Blocked() && R.Game->Panel.IsEmpty() &&
        (R.Game->External || R.Game->Seated) && !Flight.State.StellarTransfer && !Flight.State.InterstellarTransfer;
    ManeuverJets(Eye,DriveClock,ManualJets ? Flight.ManeuverOrder : FVector2f::ZeroVector,!R.VesselPlayerRoot.IsValid());
    if(!WorldReferenceAttempted){''')
        return once(t,'    // Port and transit elements belong','    ManeuverJets(Eye,Clock,FVector2f::ZeroVector);\n    // Port and transit elements belong')
    edit('WayfarerFlightVisuals.cpp',visuals)
    def observer(t):
        start=t.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
        end=t.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))',start)
        return t[:start]+(HERE/'flight_shots.inl').read_text('utf8')+t[end:]
    edit(Path(audit).name,observer)
    return pins,hashes

def build():
    pins,hashes=sources()
    with art.background_scope(OUT,task='Compile isolated K01 manoeuvring control and exhaust presentation'):
        if not (OBS/'build.json').exists() or game.read(OBS/'build.json')['sourceHashes']!=hashes:
            lamp=gear.base.lamp
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(OBS,809,isolated_sources=pins)
    assert game.read(OBS/'build.json')['sourceHashes']==hashes

def capture(height):
    binary=OBS/game.read(OBS/'build.json')['binary']
    assets=gear.mount(base.OUT)
    still=height==1080
    os.environ['WF_PORT923_STILLS']='1' if still else '0'
    frames=[0,9,16] if still else list(range(17))
    files=[f'{d}-{f:02}.png' for d in DIRECTIONS for f in frames]
    folder=OUT/'shipping'/game.digest(binary)[:12]/os.environ.get('WF_PORT923_TAKE','whole-ship')/str(height)
    four=lambda face:{f'{end}-{side}-{face}' for end in ('fore','aft') for side in ('port','starboard')}
    groups=[four('lower'),four('upper'),{'side-starboard'},{'side-port'}]
    axis=((2,1),(2,-1),(1,-1),(1,1))
    def validate(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged'],m.keys()
        assert [s['file'] for s in m['samples']]==files
        for i,row in enumerate(m['samples']):
            d=i//len(frames); f=frames[i%len(frames)]
            assert set(row['active'])==(groups[d] if 4<=f<=11 else set()),row
            pos=[float(v) for v in re.findall(r'=([-\d.]+)',row['shiftCm'])]
            k,direction=axis[d]
            cm=max(0,min(8,f-3))*(40. if d<2 else 24.)
            assert abs(pos[k]*direction-cm)<.2 and all(abs(v)<.2 for j,v in enumerate(pos) if j!=k),row
            assert row['vpHeight']==height and not row['stop'],row
    if not (folder/'phase-110.json').exists():
        with art.background_scope(OUT,task='Capture four manual translations in the whole-ship Shipping viewport'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                height=height,fixed_step=True,expected_images=files,distribution_check=validate,
                shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json')
    assert report['actualPackagedClient'] and not report['personalSaveAccessed']
    validate(report['presentationMetrics'])
    hfov={d:float(os.getenv('WF_PORT923_'+d.upper()+'_FOV',v)) for d,v in zip(DIRECTIONS,(87,94,70,70))}
    game.write(OUT/f'result-{height}.json',dict(directory=str(folder),frames=len(files),binary=game.digest(binary),hfov=hfov))

def playable():
    binary=OBS/game.read(OBS/'build.json')['binary']
    for height in (720,1080):assert game.read(OUT/f'result-{height}.json')['binary']==game.digest(binary)
    art.prepare_playable(binary,output=OUT,build_name='K01-PortFire923-'+game.digest(binary)[:12],
        release_manifest=art.NORMAL/'static.json',overlay=gear.mount(base.OUT),shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    row=game.read(OUT/'playable.json')
    launcher=Path(row['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(OLD['launcher'],launcher)
    launcher_hash=game.digest(launcher)
    assert launcher_hash==game.digest(Path(OLD['launcher']))
    game.write(OUT/'playable.json',dict(row,launcher=str(launcher),launcherSha256=launcher_hash,installedOnDesktop=False))

if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:
        if op=='prepare':sources()
        elif op=='build':build()
        elif op=='playable':playable()
        else:capture(int(op))

