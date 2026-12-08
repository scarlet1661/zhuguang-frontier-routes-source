"""Isolated K-01 roof inspection/repair interaction and Shipping sampling."""
from stage import *
from K01RoofService935.client import vec
import shutil
obs=out/'observer'
gem=art.LAB.parent/'交付包/Antigravity-逐光美术/MAIN935-机顶检修口改向与指定帧复看'
mounts=game.read(out/'model/mounts.json')
def once(text,old,new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new)
def mechanisms(t):
    s='    auto Support=[&](FString Id,FVector P,FVector Ext,FQuat Rotation){'
    add='''    auto AddServicePart=[&](const TCHAR* Id,const TCHAR* Mesh,const FVector& P,bool Visible){
        const FString Name=FString(TEXT("SM_K01_Vent937"))+Mesh,Tag=FString(TEXT("Vent937"))+Id;
        auto* Asset=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/K01VentService937/Meshes/")+Name+TEXT(".")+Name));
        if(!ensure(Asset))return;
        auto* M=NewObject<UStaticMeshComponent>(Ship,FName(*Tag));
        Ship->AddInstanceComponent(M);M->SetupAttachment(Ship->GetRootComponent());M->SetStaticMesh(Asset);
        M->SetMobility(EComponentMobility::Movable);M->SetRelativeLocation(P);M->SetVisibility(Visible);
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCanEverAffectNavigation(false);
        M->RegisterComponent();N.Add(Tag,M);
    };
'''
    for label,mesh in [('Cartridge','Cartridge'),('Spare','Cartridge'),('Thumb','Thumb'),('Disconnect','Disconnect')]:
        add+='    AddServicePart(TEXT("'+label+'"),TEXT("'+mesh+'"),'+vec(mounts[mesh])+','+('false' if label=='Spare' else 'true')+');\n'
    t=once(t,s,add+s)
    # Both actions share the accepted capsule-based reach test.
    t=once(t,'bool AWayfarerMechanisms::ToggleVentCover(ACharacter* Person){','bool AWayfarerMechanisms::CanReachVent(ACharacter* Person){')
    t=once(t,'    RoofVentRequested=!RoofVentRequested;return true;',"""    return true;
}
bool AWayfarerMechanisms::ToggleVentCover(ACharacter* Person){
    if(VentServiceClock>=0||!CanReachVent(Person))return false;
    RoofVentRequested=!RoofVentRequested;return true;""")
    body=(here/'service.inl').read_text('utf8')
    for label,value in mounts.items():body=body.replace('@'+label+'@',vec(value))
    s='void AWayfarerMechanisms::AdvanceVentCover(float Dt){'
    t=once(t,s,body+'\n'+s+'\n    StepVentService(Dt);')
    t=once(t,'RoofVentTravel>=.999f?1.f:0.f','(RoofVentTravel>=.999f && (VentServiceClock<0 || VentServiceClock>=6.80f))?1.f:0.f')
    s='if(!ToggleVentCover(User)&&RoofServiceClock<0)'
    return once(t,s,'if(PC->IsInputKeyDown(EKeys::LeftShift)||PC->IsInputKeyDown(EKeys::RightShift)){BeginVentService(User);}\n                else '+s)
def audit(t):
    t=once(t,'Step==5||Step==212','Step==5')
    t=once(t,'(Step>=88&&Step<=126)||(Step>=171&&Step<=209)','Step>=88&&Step<=126')
    t=once(t,'Step==130||Step==153','Step==130||Step==247')
    t=once(t,'if(Step==171 &&','if(Step==266 &&')
    s='            R.Ship->AdvanceVentCover(1./12.);'
    t=once(t,s,'''            if(Step==152 && !R.Ship->BeginVentService(&Pilot))return TraceFailure(TEXT("module service reach"));
            if(Step==180 && (R.Ship->BeginVentService(&Pilot)||R.Ship->ToggleVentCover(&Pilot)))return TraceFailure(TEXT("access during extraction"));
'''+s)
    s='{"hatch",R.Ship->RoofVentTravel}'
    return once(t,s,s+''',{"serviceSeconds",R.Ship->VentServiceClock},{"spareSeated",R.Ship->SpareInSocket},
                {"oldVisible",Component(TEXT("Vent937Cartridge"))->IsVisible()},{"newVisible",Component(TEXT("Vent937Spare"))->IsVisible()},
                {"oldZ",Part(TEXT("Vent937Cartridge")).GetLocation().Z},{"newZ",Part(TEXT("Vent937Spare")).GetLocation().Z},
                {"thumbY",Part(TEXT("Vent937Thumb")).GetLocation().Y},{"disconnectYaw",Part(TEXT("Vent937Disconnect")).Rotator().Yaw}''')
def build():
    lamp=gear.base.lamp
    obs.mkdir(exist_ok=True,parents=True)
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    hashes=game.read(previous/'observer/build.json')['sourceHashes'].copy()
    chain=(last.attitude.fade.prior.OBS,last.attitude.fade.aft.OBS,last.attitude.fade.OBS,last.attitude.OBS,last.last.OBS,last.OBS,art.EVIDENCE/'K01FlushLadder932/observer',art.EVIDENCE/'K01LadderRetract934/observer',art.EVIDENCE/'K01RoofService935/observer',previous/'observer')
    for k,h in hashes.items():
        for path in chain:
            f=path/Path(k).name
            if f.exists():pins[k]=f
        assert game.digest(pins.get(k,src/k))==h,k
    def header(t):
        marker='    void AdvanceVentCover(float Dt);'
        return once(t,marker,'    bool CanReachVent(ACharacter* Person);\n    bool BeginVentService(ACharacter* Person);\n    void StepVentService(float Dt);\n    float VentServiceClock=-1;\n    bool SpareInSocket=false;\n'+marker)
    for name,func in [('WayfarerMechanisms.cpp',mechanisms),('WayfarerMechanisms.h',header),(Path(lamp.basis.observe.OWNER).name,audit)]:
        k=next(k for k in hashes if k.endswith('/'+name))
        target=obs/name
        data=func(pins[k].read_text('utf8')).encode('utf8')
        if not target.exists() or target.read_bytes()!=data:target.write_bytes(data)
        pins[k]=target;hashes[k]=game.digest(target)
    if not (obs/'build.json').exists() or game.read(obs/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(out,task='Compile playable cartridge exchange and camera sampler'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(obs,809,isolated_sources=pins)
    assert game.read(obs/'build.json')['sourceHashes']==hashes
def playable():
    pack=gear.mount(out);b=obs/game.read(obs/'build.json')['binary']
    evidence=game.read(out/'shipping/720/capture_summary.json')
    assert evidence['binarySha256']==game.digest(b) and evidence['bundleManifestSha256']==game.digest(pack/'files.json')
    old=game.read(previous/'playable.json')
    art.prepare_playable(b,output=out,build_name='K01-VentService937-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    r=game.read(out/'playable.json');launcher=Path(r['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(old['launcher'],launcher)
    game.write(out/'playable.json',dict(r,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for act in sys.argv[1:]:{'build':build,'playable':playable}[act]()
