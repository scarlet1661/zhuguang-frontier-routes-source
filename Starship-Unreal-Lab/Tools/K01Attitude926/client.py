"""Local K-01 attitude-control candidate on the accepted twelve-outlet client."""
from pathlib import Path
import os, sys, shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01JetFade925 import client as fade
art,gear,game=fade.art,fade.gear,fade.game
once=fade.once
OUT=art.EVIDENCE/HERE.name
OBS=OUT/'observer'
OLD=game.read(fade.OUT/'playable.json')
names=('pitch-up','pitch-down','roll-left','roll-right','barrel-right','barrel-left')
counts=(36,36,93,93,89,89)
def build():
    lamp=gear.base.lamp
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    hashes=game.read(fade.OBS/'build.json')['sourceHashes'].copy()
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    pins['WayfarerRuntime/Private/WayfarerMechanisms.cpp']=gear.OUT/'observer/WayfarerMechanisms.cpp'
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for k in hashes:
        for folder in (fade.prior.OBS,fade.aft.OBS,fade.OBS):
            p=folder/Path(k).name
            if p.is_file():pins[k]=p
    assert all(game.digest(pins.get(k,src/k))==sha for k,sha in hashes.items())
    OBS.mkdir(parents=True,exist_ok=True)
    def edit(name,fn):
        key=next(k for k in hashes if k.endswith('/'+name))
        p=OBS/name;p.write_bytes(fn(pins.get(key,src/key).read_text('utf8')).encode('utf8'));pins[key]=p;hashes[key]=game.digest(p)
    def flight_header(t):
        t=once(t,'    WFData::Map InterstellarTransfer;', '''    WFData::Map InterstellarTransfer;
    float Roll=0;
    FQuat Rotation() const {return FRotator(FMath::RadiansToDegrees(Pitch),-FMath::RadiansToDegrees(Yaw),FMath::RadiansToDegrees(Roll)).Quaternion();}''')
        t=once(t,'return FRotator(FMath::RadiansToDegrees(State.Pitch),-FMath::RadiansToDegrees(State.Yaw),0).Quaternion();','return State.Rotation();')
        t=once(t,'float Lateral=0);','float Lateral=0,float RollKey=0,bool BodyControl=false);')
        t=once(t,'    float MainDriveOrder=', '''    FVector2f AttitudeJets=FVector2f::ZeroVector,ArcJets=FVector2f::ZeroVector;
    void EndAttitude(){PitchRate=RollRate=BarrelTime=0;BarrelSide=0;AttitudeJets=ArcJets=FVector2f::ZeroVector;}
    float MainDriveOrder=''')
        t=once(t,'void SuspendManual(){ManualThrottle=0;}','void SuspendManual(){ManualThrottle=0;EndAttitude();}')
        return once(t,'    float Clock=0,ManualThrottle', '''    float PitchRate=0,RollRate=0,BarrelTime=0;
    int BarrelSide=0;
    bool BarrelKeyHeld=false;
    FQuat BarrelFrame=FQuat::Identity;
    FVector3f AdvanceAttitude(float Delta,float PitchKey,float RollKey,bool BarrelPressed);
    float Clock=0,ManualThrottle''')
    edit('WayfarerFlight.h',flight_header)
    def flight(t):
        t=once(t,'void FWayfarerFlight::Tick(float', (HERE/'attitude.inl').read_text('utf8')+'\nvoid FWayfarerFlight::Tick(float')
        t=once(t,'bool AtHelm,float Vertical,float Lateral)','bool AtHelm,float Vertical,float Lateral,float RollKey,bool BodyControl)')
        t=once(t,'    ManeuverOrder=FVector2f::ZeroVector;', '''    ManeuverOrder=AttitudeJets=ArcJets=FVector2f::ZeroVector;
    const bool BarrelPressed=BodyControl && FMath::Abs(RollKey)==2.f && !BarrelKeyHeld;
    BarrelKeyHeld=FMath::Abs(RollKey)==2.f;
    if (!BodyControl || !AtHelm || !BoardingStowed || !State.Dock.IsEmpty() || SaveFailed || State.StellarTransfer || State.InterstellarTransfer)
        EndAttitude();''')
        t=t.replace('Manual.SizeSquared()>0||Vertical!=0||Lateral!=0','Manual.SizeSquared()>0||Vertical!=0||Lateral!=0||RollKey!=0')
        t=once(t,'const auto Before=State;','const auto Before=State;\n        const bool Assisted=BarrelSide!=0 || (BarrelPressed && Speed>1.f);')
        t=once(t,'Cruise=false;State.Yaw=','Cruise=false;if(!Assisted)State.Yaw=')
        t=once(t,'            State.Pitch=FMath::Clamp(State.Pitch+', '            if(!BodyControl)State.Pitch=FMath::Clamp(State.Pitch+')
        t=once(t,'        float Throttle=ManualThrottle;', '''        const FVector3f Arc=BodyControl && AtHelm && !Cruise ? AdvanceAttitude(Delta,Manual.Y,RollKey,BarrelPressed) : FVector3f::ZeroVector;
        if(Cruise){EndAttitude();State.Roll=Move(State.Roll,0.f,Delta);}
        float Throttle=ManualThrottle;''')
        t=once(t,'const auto Proposed=State.Position+AdvanceLocalDrive(Throttle,Delta)+Delta*(Right*(Order.X*12.f)+FVector3f(0,Order.Y*20.f,0));','''FVector3f Translation=Right*(Order.X*12.f)+FVector3f(0,Order.Y*20.f,0);
        if(BodyControl && !FMath::IsNearlyZero(State.Roll)){
            const FVector World=State.Rotation().RotateVector(FVector(0,Order.X*12.f,Order.Y*20.f));
            Translation=FVector3f(World.Y,World.Z,-World.X);
        }
        const auto Proposed=State.Position+AdvanceLocalDrive(Throttle,Delta)+Delta*Translation+Arc;''')
        t=once(t,'State=Candidate;ManeuverOrder=Order;', 'State=Candidate;ManeuverOrder=Order+ArcJets;')
        t=once(t,'else {State=Before;Speed=ManualThrottle=0;', 'else {State=Before;EndAttitude();Speed=ManualThrottle=0;')
        t=once(t,'Candidate.Pitch=Move(State.Pitch,0,Delta);','Candidate.Pitch=Move(State.Pitch,0,Delta);Candidate.Roll=Move(State.Roll,0.f,Delta);')
        t=once(t,'Candidate.Yaw=Candidate.Pitch=0;', 'Candidate.Yaw=Candidate.Pitch=Candidate.Roll=0;')
        t=once(t,'auto Proposed=State;Proposed.Position=Next.Position;', 'auto Proposed=State;Proposed.Roll=Move(State.Roll,0.f,Delta);Proposed.Position=Next.Position;')
        t=t.replace('Proposed.Yaw=Proposed.Pitch=0;', 'Proposed.Yaw=Proposed.Pitch=Proposed.Roll=0;').replace('State.Dock=Destination;State.Yaw=State.Pitch=0;', 'State.Dock=Destination;State.Yaw=State.Pitch=State.Roll=0;')
        return once(t,'void FWayfarerFlight::Stop(){Cruise=', 'void FWayfarerFlight::Stop(){EndAttitude();Cruise=')
    edit('WayfarerFlight.cpp',flight)
    edit('WayfarerSurfacePort.cpp',lambda t:once(t,'return FRotator(FMath::RadiansToDegrees(S.Pitch),-FMath::RadiansToDegrees(S.Yaw),0).Quaternion();','return S.Rotation();'))
    def session(t):
        t=once(t,'if(!F.SceneContext.IsEmpty())Set(D,"scene_context"', 'if(!FMath::IsNearlyZero(F.Roll))Set(D,"roll",double(F.Roll));if(!F.SceneContext.IsEmpty())Set(D,"scene_context"')
        t=once(t,'R.Pitch=N(F,"pitch");R.SceneContext=', 'R.Pitch=N(F,"pitch");R.Roll=Has(F,"roll")?N(F,"roll"):0.;R.SceneContext=')
        return once(t,'auto Numbers=Pos;Numbers.Add(Get(F,"yaw"));','if(Has(F,"roll")&&(!Number(Get(F,"roll"))||!FMath::IsFinite(N(F,"roll"))||FMath::Abs(N(F,"roll"))>PI+.0001))return false;\n    auto Numbers=Pos;Numbers.Add(Get(F,"yaw"));')
    edit('WayfarerSession.cpp',session)
    edit('WayfarerGameplay.h',lambda t:once(t,'float Lateral=0);','float Lateral=0,float RollKey=0,bool BodyControl=false);'))
    def gameplay(t):
        t=once(t,'float Vertical,float Lateral){Flight.ManeuverOrder=FVector2f::ZeroVector;', 'float Vertical,float Lateral,float RollKey,bool BodyControl){Flight.ManeuverOrder=Flight.AttitudeJets=FVector2f::ZeroVector;')
        return once(t,'External||Seated,Vertical,Lateral);','External||Seated,Vertical,Lateral,RollKey,BodyControl);')
    edit('WayfarerGameplay.cpp',gameplay)
    edit('WayfarerGameRuntime.h',lambda t:once(once(t,'    FVector2f TranslationKeys','    float RollKeys(TFunctionRef<bool(const FKey&)> IsDown) const;\n    FVector2f TranslationKeys'),'float Lateral=0);','float Lateral=0,float RollKey=0);'))
    def runtime(t):
        t=once(t,'FVector2f AWayfarerGameRuntime::TranslationKeys', '''float AWayfarerGameRuntime::RollKeys(TFunctionRef<bool(const FKey&)> IsDown) const
{
    if (!Game || Game->Blocked() || !Game->Panel.IsEmpty() || !(Game->External||Game->Seated) ||
        PursuitPractice.IsSet() || VesselPlayerRoot.IsValid()) return 0.f;
    const int Side=int(IsDown(EKeys::Period))-int(IsDown(EKeys::Comma));
    return (IsDown(EKeys::LeftShift)||IsDown(EKeys::RightShift)) ? 2.f*Side : Side;
}
FVector2f AWayfarerGameRuntime::TranslationKeys''')
        t=once(t,'FVector3f Manual,float Vertical,float Lateral)','FVector3f Manual,float Vertical,float Lateral,float RollKey)')
        t=once(t,'Game->TickNavigation(.02f,VesselStowed(),Manual,Vertical,Lateral);','Game->TickNavigation(.02f,VesselStowed(),Manual,Vertical,Lateral,RollKey,!VesselPlayerRoot.IsValid());')
        t=once(t,'Game->Flight.ManeuverOrder=FVector2f::ZeroVector;}','Game->Flight.ManeuverOrder=FVector2f::ZeroVector;Game->Flight.EndAttitude();}')
        t=once(t,'    FVector2f Input=FVector2f::ZeroVector;', '    float RollKey=0;FVector2f Input=FVector2f::ZeroVector;')
        t=once(t,'Input=TranslationKeys([PC](const FKey& Key){return PC->IsInputKeyDown(Key);});','{auto Down=[PC](const FKey& Key){return PC->IsInputKeyDown(Key);};Input=TranslationKeys(Down);RollKey=RollKeys(Down);}')
        return once(t,'Simulate(Delta,Manual,Input.Y,Input.X);','Simulate(Delta,Manual,Input.Y,Input.X,RollKey);')
    edit('WayfarerGameRuntime.cpp',runtime)
    edit('WayfarerFlightVisuals.h',lambda t:once(t,'FVector2f Order,float Delta,bool Available','FVector2f Order,FVector2f Angular,float Delta,bool Available'))
    def visuals(t):
        t=once(t,'FVector2f Order,float Delta,bool Available','FVector2f Order,FVector2f Angular,float Delta,bool Available')
        t=once(t,'const bool Commanded = Axis.Y*Order.X+Axis.Z*Order.Y < -.0001;', '''const float VerticalMoment=Angular.X*FMath::Sign(Port.Exit.X)-Angular.Y*FMath::Sign(Port.Exit.Y);
        const float Demand=FMath::Clamp(float(-Axis.Y*Order.X-Axis.Z*(Order.Y+VerticalMoment)),0.f,1.f);
        const bool Commanded=Demand>ManeuverPhase[I];''')
        t=once(t,'FMath::FInterpConstantTo(Phase,Commanded ? 1.f : 0.f,','FMath::FInterpConstantTo(Phase,Demand,')
        t=once(t,'DriveClock,Flight.ManeuverOrder,Delta','DriveClock,Flight.ManeuverOrder,Flight.AttitudeJets,Delta')
        return once(t,'Clock,FVector2f::ZeroVector,0.f,false','Clock,FVector2f::ZeroVector,FVector2f::ZeroVector,0.f,false')
    edit('WayfarerFlightVisuals.cpp',visuals)
    def camera(t):
        return once(t,'Camera->SetWorldRotation(HullView+BerthLookOffset);','''const FRotator Look=HullView+BerthLookOffset;
    if(Runtime && Runtime->Game && FMath::Abs(Runtime->Game->Flight.State.Roll)>.00001f){
        const FVector Up=Runtime->Game->NavigationRotation().UnrotateVector(FVector::UpVector);
        Camera->SetWorldRotation(FMath::Abs(Up.Dot(Look.Vector()))<.998 ? FRotationMatrix::MakeFromXZ(Look.Vector(),Up).Rotator() : Look);
    }else Camera->SetWorldRotation(Look);''')
    edit('WayfarerCharacter.cpp',camera)
    def observer(t):
        start=t.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
        end=t.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))',start)
        return t[:start]+(HERE/'shots.inl').read_text('utf8')+'\n'+t[end:]
    edit('WayfarerAssets382Audit.inl',observer)
    if not (OBS/'build.json').exists() or game.read(OBS/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(OUT,task='Build K01 manual attitude control and force-pair visuals in isolated Shipping'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(OBS,809,isolated_sources=pins)
    assert game.read(OBS/'build.json')['sourceHashes']==hashes
def capture(height=720,wide=False):
    from K01Attitude926.verify import validate
    binary=OBS/game.read(OBS/'build.json')['binary']
    take='wide-1080' if wide else 'stern' if height==720 else 'stern-1080'
    os.environ['WF_ATTITUDE926_WIDE']='1' if wide else '0'
    assets=gear.mount(fade.aft.OUT)
    assert game.digest(assets/'files.json')==OLD['bundleSha256']
    folder=OUT/'shipping'/game.digest(binary)[:12]/take
    files=[f'{name}-{i:03d}.png' for name,count in zip(names,counts) if not wide or not name.startswith('pitch') for i in range(count)]
    if not (folder/'captures.json').exists():
        with art.background_scope(OUT,task='Photograph actual local manual pitch, bank and helical rolls at a fixed inertial viewpoint'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                height=height,fixed_step=True,expected_images=files,distribution_check=lambda m:validate(m,files,height),shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    r=game.read(folder/'phase-110.json');assert r['actualPackagedClient'] and not r['personalSaveAccessed']
    validate(r['presentationMetrics'],files,height)
    record='review-wide.json' if wide else 'result.json' if height==720 else 'result-1080.json'
    game.write(OUT/record,dict(directory=str(folder),binary=game.digest(binary),samples=len(files)))
def playable():
    b=OBS/game.read(OBS/'build.json')['binary'];assert game.read(OUT/'result.json')['binary']==game.digest(b)
    art.prepare_playable(b,output=OUT,build_name='K01-Attitude926-'+game.digest(b)[:12],release_manifest=art.NORMAL/'static.json',
        overlay=gear.mount(fade.aft.OUT),shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    p=game.read(OUT/'playable.json');launcher=Path(p['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(OLD['launcher'],launcher)
    assert game.digest(launcher)==OLD['launcherSha256']
    game.write(OUT/'playable.json',dict(p,launcher=str(launcher),launcherSha256=OLD['launcherSha256'],installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:
        if op=='wide-build':
            OBS=OUT/'observer-wide'
            build()
            continue
        if op=='wide':
            OBS=OUT/'observer-wide'
            capture(1080,True)
            continue
        if op=='fullhd':
            capture(1080)
            continue
        if op not in ('build','capture','playable'):raise ValueError(op)
        globals()[op]()

