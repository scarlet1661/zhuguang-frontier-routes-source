"""Re-use the mounted twelve ports; change their visible ignition and shutdown only."""
from pathlib import Path
import os
import shutil
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01AftPorts924 import client as aft
prior=aft.previous
art,game,gear=aft.art,aft.game,aft.gear
OUT=art.EVIDENCE/HERE.name
OBS=OUT/'observer'
OLD=game.read(aft.OUT/'playable.json')
once=prior.once
def build():
    lamp=gear.base.lamp
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    hashes=game.read(aft.OBS/'build.json')['sourceHashes'].copy()
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    pins['WayfarerRuntime/Private/WayfarerMechanisms.cpp']=gear.OUT/'observer/WayfarerMechanisms.cpp'
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for k in hashes:
        for folder in (prior.OBS,aft.OBS):
            p=folder/Path(k).name
            if p.is_file():pins[k]=p
    assert all(game.digest(pins.get(k,src/k))==sha for k,sha in hashes.items())
    OBS.mkdir(parents=True,exist_ok=True)
    def edit(name,fn):
        key=next(k for k in hashes if k.endswith('/'+name))
        dst=OBS/name
        dst.write_bytes(fn(pins.get(key,src/key).read_text('utf8')).encode('utf8'))
        pins[key]=dst
        hashes[key]=game.digest(dst)
    edit('WayfarerFlightVisuals.h', lambda t:once(t,'FVector2f Order,bool Prepare=false);','FVector2f Order,float Delta,bool Available,bool Prepare=false);\n    TArray<float> ManeuverPhase;'))
    def visuals(t):
        t=once(t,'FVector2f Order,bool Prepare)','FVector2f Order,float Delta,bool Available,bool Prepare)')
        t=once(t,'        for (const FOutlet& Port : Outlets)', '        ManeuverPhase.Init(0.f,UE_ARRAY_COUNT(Outlets));\n        for (const FOutlet& Port : Outlets)')
        t=once(t,'SetScalarParameterValue(TEXT("Intensity"),4.5f)','SetScalarParameterValue(TEXT("Intensity"),0.f)')
        t=once(t,'        const bool Firing = Quality>0 && Axis.Y*Order.X+Axis.Z*Order.Y < -.0001;', '''        const bool Commanded = Axis.Y*Order.X+Axis.Z*Order.Y < -.0001;
        float& Phase = ManeuverPhase[I];
        const float PreviousPhase = Phase;
        constexpr float RiseSeconds=.16f, FallSeconds=.24f;
        Phase = Available && Quality>0
            ? FMath::FInterpConstantTo(Phase,Commanded ? 1.f : 0.f,FMath::Max(Delta,0.f),Commanded ? 1.f/RiseSeconds : 1.f/FallSeconds)
            : 0.f;
        if (Phase < UE_KINDA_SMALL_NUMBER) Phase=0.f;
        if (Phase > 1.f-UE_KINDA_SMALL_NUMBER) Phase=1.f;
        const float Strength = Phase*Phase*(3.f-2.f*Phase);
        const bool Firing = Phase>0.f;''')
        t=once(t,'        if (Card->GetVisibleFlag()!=Firing)', '''        if (Phase!=PreviousPhase) {
            for (auto* Layer : {Card,Cone})
                CastChecked<UMaterialInstanceDynamic>(Layer->GetMaterial(0))->SetScalarParameterValue(TEXT("Intensity"),4.5f*Strength);
        }
        if (Card->GetVisibleFlag()!=Firing)''')
        t=once(t,'        constexpr double Length=224.;', '''        const double Length=224.*(.12+.88*Strength);
        const double WidthFactor=.36+.64*Strength;''')
        t=once(t,'FVector(Length/100.,.64,1.)','FVector(Length/100.,.64*WidthFactor,1.)')
        t=once(t,'FVector(Length/300.,.40,.40)','FVector(Length/300.,.40*WidthFactor,.40*WidthFactor)')
        t=once(t,'ManualJets ? Flight.ManeuverOrder : FVector2f::ZeroVector,!R.VesselPlayerRoot.IsValid()', 'Flight.ManeuverOrder,Delta,ManualJets,!R.VesselPlayerRoot.IsValid()')
        return once(t,'ManeuverJets(Eye,Clock,FVector2f::ZeroVector);','ManeuverJets(Eye,Clock,FVector2f::ZeroVector,0.f,false);')
    edit('WayfarerFlightVisuals.cpp',visuals)
    def observer(t):
        shots=(prior.HERE/'flight_shots.inl').read_text('utf8')
        new=once(shots,'static bool Still=FPlatformMisc::GetEnvironmentVariable(TEXT("WF_PORT923_STILLS"))==TEXT("1");','const bool Close=FPlatformMisc::GetEnvironmentVariable(TEXT("WF_JET925_CLOSE"))==TEXT("1");')
        new=once(new,'const int Per=Still ? 3 : 17, Direction=Step/Per, Local=Step%Per;', 'constexpr int Per=17; const int Direction=Close ? 3 : Step/Per, Local=Step%Per;')
        new=once(new,'const int Frame=Still ? (Local==0?0:Local==1?9:16) : Local;', 'const int Frame=2*Local;')
        new=once(new,'T>=4 && T<=11 && Key==Keys[Direction]', '((T>=2 && T<=9) || (Direction==2 && T>=14 && T<=17)) && Key==Keys[Direction]')
        new=once(new,'int First=Still ? (Local==0?0:Local==1?1:10) : Frame;', 'const int First=Local==0 ? 0 : Frame-1;')
        new=once(new,'const FVector Eye=Cameras[Direction]-Shift;','const FVector Eye=Close ? Cameras[Direction] : Cameras[Direction]-Shift;')
        new=once(new,'Still ? 28 : 4','4')
        new=once(new,'List Firing; int ConeCount=0;', 'List Layers,Firing; int ConeCount=0;')
        new=once(new,'for (auto* C:Parts) if(C->IsVisible()) {','''for (auto* C:Parts) {
                const bool Card=C->ComponentHasTag(TEXT("ManeuverCard")), Cone=C->ComponentHasTag(TEXT("ManeuverCone"));
                if (!Card && !Cone) continue;
                float Level=0;
                if (!Need(C->GetMaterial(0)->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Intensity")),Level),TEXT("mounted plume intensity"))) return Result(false);
                Layers.Add(V(Make({{"port",C->ComponentTags[0].ToString()},{"card",Card},{"on",C->IsVisible()},
                    {"intensity",Level},{"lengthCm",C->GetComponentScale().X*(Card?100.:300.)}})).Data);
                if (!C->IsVisible()) continue;''')
        new=once(new,'{"active",Firing},{"shiftCm"', '{"active",Firing},{"layers",Layers},{"shiftCm"')
        new=once(new,'++Step==4*Per','++Step==(Close?1:4)*Per')
        return once(t,shots,new)
    edit('WayfarerAssets382Audit.inl',observer)
    if not (OBS/'build.json').exists() or game.read(OBS/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(OUT,task='Build isolated Shipping with time-based manoeuvring flames'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(OBS,809,isolated_sources=pins)
    assert game.read(OBS/'build.json')['sourceHashes']==hashes

def capture(close):
    from K01JetFade925.verify import validate
    binary=OBS/game.read(OBS/'build.json')['binary']
    assets=gear.mount(aft.OUT)
    assert game.digest(assets/'files.json')==OLD['bundleSha256']
    os.environ['WF_JET925_CLOSE']='1' if close else '0'
    for side in ('UP','DOWN','LEFT','RIGHT'):
        for suffix in ('CAM','AIM','FOV'):os.environ.pop('WF_PORT923_'+side+'_'+suffix,None)
    if close:
        os.environ['WF_PORT923_RIGHT_CAM']='X=-1330 Y=-1350 Z=235'
        os.environ['WF_PORT923_RIGHT_AIM']='X=-966 Y=-626 Z=160'
        os.environ['WF_PORT923_RIGHT_FOV']='36'
    mode='near' if close else 'whole'
    h=1080 if close else 720
    names=[f'{d}-{i:02d}.png' for d in (('right',) if close else prior.DIRECTIONS) for i in range(0,33,2)]
    folder=OUT/'shipping'/game.digest(binary)[:12]/mode
    verify=lambda m:validate(m,names,h)
    if not (folder/'captures.json').exists():
        with art.background_scope(OUT,task='Photograph ignition, release and rapid re-ignition on actual manual flight input'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                height=h,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json')
    assert report['actualPackagedClient'] and not report['personalSaveAccessed']
    verify(report['presentationMetrics'])
    game.write(OUT/(mode+'.json'),dict(directory=str(folder),binary=game.digest(binary),frames=len(names)))
def playable():
    binary=OBS/game.read(OBS/'build.json')['binary']
    for mode in ('near','whole'):assert game.read(OUT/(mode+'.json'))['binary']==game.digest(binary)
    art.prepare_playable(binary,output=OUT,build_name='K01-JetFade925-'+game.digest(binary)[:12],release_manifest=art.NORMAL/'static.json',
        overlay=gear.mount(aft.OUT),shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    p=game.read(OUT/'playable.json');launcher=Path(p['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(OLD['launcher'],launcher)
    assert game.digest(launcher)==OLD['launcherSha256']
    game.write(OUT/'playable.json',dict(p,launcher=str(launcher),launcherSha256=OLD['launcherSha256'],installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:
        if op=='build':build()
        elif op in ('near','whole'):capture(op=='near')
        elif op=='playable':playable()
        else:raise ValueError(op)

