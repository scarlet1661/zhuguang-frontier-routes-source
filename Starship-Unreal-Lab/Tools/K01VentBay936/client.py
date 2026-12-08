"""Compile the real interactive rig using the accepted isolated client sources."""
from stage import *
from K01RoofService935.client import last,vec
import shutil
obs=out/'observer'
spec=game.read(out/'model/rig.json')
gem=art.LAB.parent/'交付包/Antigravity-逐光美术/MAIN935-机顶检修口改向与指定帧复看'
def once(t,s,v):
    assert t.count(s)==1,(s,t.count(s))
    return t.replace(s,v)
def build():
    lamp=gear.base.lamp
    obs.mkdir(exist_ok=True,parents=True)
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hashes=game.read(prior/'observer/build.json')['sourceHashes'].copy()
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for k,h in hashes.items():
        for path in (last.attitude.fade.prior.OBS,last.attitude.fade.aft.OBS,last.attitude.fade.OBS,last.attitude.OBS,last.last.OBS,last.OBS,art.EVIDENCE/'K01FlushLadder932/observer',art.EVIDENCE/'K01LadderRetract934/observer',prior/'observer'):
            f=path/Path(k).name
            if f.exists():pins[k]=f
        assert game.digest(pins.get(k,src/k))==h,k
    def edited(name,func):
        k=next(k for k in hashes if k.endswith('/'+name))
        dst=obs/name
        result=func(pins[k].read_text('utf8')).encode('utf8')
        if not dst.exists() or dst.read_bytes()!=result:dst.write_bytes(result)
        pins[k]=dst;hashes[k]=game.digest(dst)
    piv=spec['pivots']
    def mechanisms(t):
        at='    auto Support=[&](FString Id,FVector P,FVector Ext,FQuat Rotation){'
        block='''    auto AddVentPart=[&](const TCHAR* Id,const FVector P){
        const FString Name=FString(TEXT("SM_K01_Vent936"))+Id;
        const FString Tag=FString(TEXT("Vent936"))+Id;
        auto* Asset=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/K01Vent936/Meshes/")+Name+TEXT(".")+Name));
        if(!ensure(Asset))return;
        auto* M=NewObject<UStaticMeshComponent>(Ship,FName(*Tag));
        Ship->AddInstanceComponent(M);M->SetupAttachment(Ship->GetRootComponent());
        M->SetStaticMesh(Asset);M->SetMobility(EComponentMobility::Movable);M->SetRelativeLocation(P);
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCanEverAffectNavigation(false);
        M->RegisterComponent();N.Add(Tag,M);
    };
'''
        block+=''.join('    AddVentPart(TEXT("'+n+'"),'+vec(p)+');\n' for n,p in piv.items())
        t=once(t,at,block+at)
        t=once(t,'    if(Old==RoofVentTravel)return;','''    const float PriorTest=RoofVentTest;
    // One low-speed proof stroke at the fully open service stop. Park on closing.
    RoofVentTest=FMath::FInterpConstantTo(PriorTest,RoofVentTravel>=.999f?1.f:0.f,Dt,2.45f);
    if(Old==RoofVentTravel&&PriorTest==RoofVentTest)return;''')
        s='    Nodes[TEXT("Vent935Latch")]->SetRelativeLocationAndRotation(Pivot+Door.RotateVector(Latch-Pivot),Door*Grip);'
        extra='''
    const FVector DoorAxis=@axis@,Drive=@drive@, O=@shaft@, P=@motorPin@, B=@rodPin@;
    const float GripAngle=50.f*RoofAccess::Ease(RoofVentTravel,0.,.16);
    const FQuat Input(DoorAxis,FMath::DegreesToRadians(-double(GripAngle))),Cam=Input.Inverse();
    auto LidPart=[&](const TCHAR* Id,const FVector PartOrigin,const FQuat& Local){
        Nodes[Id]->SetRelativeLocationAndRotation(Pivot+Door.RotateVector(PartOrigin-Pivot),Door*Local);
    };
    LidPart(TEXT("Vent935Latch"),Latch,Input);
    LidPart(TEXT("Vent936Pinion"),Latch,Input);
    LidPart(TEXT("Vent936Guides"),Pivot,FQuat::Identity);
    LidPart(TEXT("Vent936Cam"),Drive,Cam);
    LidPart(TEXT("Vent936Dogs"),Latch+FVector(0.,7.2*FMath::Sin(FMath::DegreesToRadians(double(GripAngle))),0.),FQuat::Identity);
    const double Stroke=RoofAccess::Ease(RoofVentTest,0.,1.);
    const FQuat Rotor(@shaftAxis@,FMath::DegreesToRadians(-14.5*Stroke));
    const FVector Pin=O+Rotor.RotateVector(B-O);
    const FQuat Align=FQuat::FindBetweenNormals((B-P).GetSafeNormal(),(Pin-P).GetSafeNormal());
    Nodes[TEXT("Vent936Rotor")]->SetRelativeLocationAndRotation(O,Rotor);
    Nodes[TEXT("Vent936Blade")]->SetRelativeLocationAndRotation(O,Rotor);
    Nodes[TEXT("Vent936Motor")]->SetRelativeLocationAndRotation(P,Align);
    Nodes[TEXT("Vent936Rod")]->SetRelativeLocationAndRotation(Pin,Align);'''
        for k in ('axis','shaft','shaftAxis','motorPin','rodPin'):extra=extra.replace('@'+k+'@',vec(spec[k]))
        extra=extra.replace('@drive@',vec(piv['Cam']))
        t=once(t,s,extra)
        t=once(t,'    const FQuat Grip('+vec(spec['axis'])+',FMath::DegreesToRadians(-50.*RoofAccess::Ease(RoofVentTravel,0.,.20)));','')
        return t
    edited('WayfarerMechanisms.cpp',mechanisms)
    edited('WayfarerMechanisms.h',lambda t:once(t,'    float RoofVentTravel=0;','    float RoofVentTest=0;\n    float RoofVentTravel=0;'))
    def audit(_):
        path=gem/'observer'/Path(lamp.basis.observe.OWNER).name
        assert game.digest(path)==game.read(gem/'observer/build.json')['sourceHashes'][lamp.basis.observe.OWNER]
        t=path.read_text('utf8')
        # Only sample transforms published by the actual ship interaction; never pose parts for the picture.
        marker='            Images.Add(V(Make({{"file",Name},{"camera",Actual.ToString()},{"rotation",Rot.ToString()},{"feet",Feet().ToString()},'
        code='''            auto Component=[&](const TCHAR* Id){return FindObjectFast<USceneComponent>(R.Ship,FName(Id));};
            for(const TCHAR* Id:{TEXT("Vent936Blade"),TEXT("Vent936Rotor"),TEXT("Vent936Motor"),TEXT("Vent936Rod")})if(!Need(Component(Id)!=nullptr,TEXT("mounted drive component")))return Result(false);
            auto Part=[&](const TCHAR* Id){return Component(Id)->GetRelativeTransform();};
            const FTransform RR=Part(TEXT("Vent936Rotor")), RB=Part(TEXT("Vent936Blade")), Rod=Part(TEXT("Vent936Rod")),Motor=Part(TEXT("Vent936Motor"));
            const FVector Pin=RR.TransformPosition(@offset@);
            const double PinError=FVector::Dist(Pin,Rod.GetLocation()),RodAxisError=FVector::CrossProduct(Pin-Motor.GetLocation(),Rod.TransformVectorNoScale(@neutral@).GetSafeNormal()).Size();
            if(!Need(RR.Equals(RB,.001)&&PinError<.015&&RodAxisError<.015,TEXT("physical blade phase and two rod pins")))return Result(false);
'''
        import math
        def diff(a,b):return [x-y for x,y in zip(a,b)]
        n=diff(spec['rodPin'],spec['motorPin']);n=[x/math.dist(spec['rodPin'],spec['motorPin']) for x in n]
        code=code.replace('@offset@',vec(diff(spec['rodPin'],spec['shaft']))).replace('@neutral@',vec(n))
        t=once(t,marker,code+marker)
        t=once(t,'{"hatch",R.Ship->RoofVentTravel},{"strideCm",LastStride}', '{"hatch",R.Ship->RoofVentTravel},{"louvreDegrees",FMath::RadiansToDegrees(RB.GetRotation().GetAngle())},{"rodPinErrorCm",PinError},{"rodAxisErrorCm",RodAxisError},{"pinToPinCm",FVector::Dist(Rod.GetLocation(),Motor.GetLocation())},{"strideCm",LastStride}')
        return t
    edited(Path(lamp.basis.observe.OWNER).name,audit)
    if not (obs/'build.json').exists() or game.read(obs/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(out,task='Compile functional service hatch and camera sampler'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(obs,809,isolated_sources=pins)
    assert game.read(obs/'build.json')['sourceHashes']==hashes
def playable():
    pack=gear.mount(out);b=obs/game.read(obs/'build.json')['binary']
    evidence=game.read(out/'shipping/720/capture_summary.json')
    assert evidence['binarySha256']==game.digest(b) and evidence['bundleManifestSha256']==game.digest(pack/'files.json')
    old=game.read(prior/'playable.json')
    art.prepare_playable(b,output=out,build_name='K01-VentBay936-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    r=game.read(out/'playable.json');launcher=Path(r['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(old['launcher'],launcher)
    game.write(out/'playable.json',dict(r,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for act in sys.argv[1:]:{'build':build,'playable':playable}[act]()

