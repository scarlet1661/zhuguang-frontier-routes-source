"""Add only MAIN497 ordinary-client capture and explicit asset allowlists."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review496'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def main():
    assert read(E/'native-current.json')['passed']
    assert not (E/'release-integration.json').exists()
    changes={}
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterstellar492Audit.inl'
    t=p.read_text('utf8')
    t=t.replace('    static Map Loaded,Before;', '    static int Leg=0;static double WalkStart=0;static FTransform InteriorFrame;static bool WalkVerified=false;\n    const bool Industrial497=FParse::Param(FCommandLine::Get(),TEXT("WayfarerIndustrial497"));\n    auto Move=Pilot.GetCharacterMovement();\n    static Map Loaded,Before;',1)
    t=t.replace('{"simulationAccelerated",true},{"manualHelmTest",false}', '{"simulationAccelerated",true},{"manualHelmTest",false},{"industrialWalking",WalkVerified}',1)
    anchor='    R.Simulate(FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f));R.RefreshInput();'
    assert t.count(anchor)==1
    t=t.replace(anchor,'''    if(Stage>=41&&Stage<=46){auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;G.SetPresentationView(false,false);}
'''+anchor,1)
    anchor='    if(Stage==12){\n'
    assert t.count(anchor)==1
    t=t.replace(anchor,'''    if(Stage==12&&Industrial497){
        if(!Until([&](){return !G.Flight.State.InterstellarTransfer&&G.LocalSceneContext()==TEXT("industrial_exchange");}))return Fail(TEXT("foreign approach context reached"));
        Control();Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
        auto Root=R.Stations->Resolve(TEXT("world/industrial_exchange"));if(!Root)return Fail(TEXT("industrial approach root"));
        const auto T=Root->GetComponentTransform();const auto Eye=T.TransformPosition(FVector(-25000,-16000,18000));
        Pilot.Camera->SetWorldLocationAndRotation(Eye,(T.TransformPosition(FVector(-2000,9000,6500))-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);
        Capture(TEXT("industrial-approach"),31);return {};
    }
    if(Stage==12||Stage==32){
''',1)
    anchor='    if(Stage==14){\n'
    assert t.count(anchor)==1
    t=t.replace(anchor,'''    if(Stage==14&&Industrial497){
        auto Root=R.Stations->Resolve(TEXT("world/industrial_exchange"));auto Inside=R.Stations->AuditStationInterior(TEXT("industrial_exchange"));
        if(!Root||!B(Inside,"ready"))return Fail(TEXT("ordinary industrial interior installed"));
        InteriorFrame=Root->GetComponentTransform();InteriorFrame.AddToTranslation(InteriorFrame.TransformVector(FVector(0,0,N(Inside,"floorShiftCm"))));
        G.ClosePanel();Pilot.Camera->bUsePawnControlRotation=true;Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);R.RefreshInput();
        Leg=0;WalkStart=FPlatformTime::Seconds();Stage=41;return {};
    }
    if(Stage==41||Stage==43||Stage==46){
        const TArray<FVector> Outbound={FVector(0,130,0),FVector(0,480,0),FVector(470,480,0),FVector(900,480,0),FVector(900,5800,0),FVector(0,5800,0),FVector(0,8500,0),FVector(0,10245,0),FVector(650,10245,0)};
        const TArray<FVector> Counter={FVector(0,10245,0),FVector(-316,10770,0)};
        const TArray<FVector> Inbound={FVector(0,10200,0),FVector(0,5800,0),FVector(900,5800,0),FVector(900,480,0),FVector(430,480,0),FVector(0,480,0),FVector(0,130,0)};
        const auto& Path=Stage==41?Outbound:Stage==43?Counter:Inbound;
        if(FPlatformTime::Seconds()-WalkStart>90||Pilot.GetActorLocation().Z<InteriorFrame.GetLocation().Z-600)return Fail(TEXT("industrial character walking timed out or fell"));
        if(Leg<Path.Num()){
            auto D=InteriorFrame.TransformPosition(Path[Leg])-Pilot.GetActorLocation();D.Z=0;
            if(D.Size()<10){Move->StopMovementImmediately();++Leg;return {};}
            PC->SetControlRotation(D.Rotation());Pilot.AddMovementInput(D.GetSafeNormal(),1,true);return {};
        }
        Move->StopMovementImmediately();Leg=0;WalkStart=FPlatformTime::Seconds();
        if(Stage==41){PC->SetControlRotation((InteriorFrame.TransformPosition(FVector(0,0,60))-Pilot.Camera->GetComponentLocation()).Rotation());Capture(TEXT("industrial-window"),42);return {};}
        if(Stage==43){
            FVector At,N0;if(!R.InteractionPoint(TEXT("station_trade"),At,N0))return Fail(TEXT("industrial counter has reachable point"));
            PC->SetControlRotation((At-Pilot.Camera->GetComponentLocation()).Rotation());
            if(R.InteractionTarget()!=TEXT("station_trade")||!Press(Pilot,EKeys::E)||G.StationService!=TEXT("station_trade")||!Click(TEXT("market")))return Fail(TEXT("walked counter E opens existing industrial market"));
            Capture(TEXT("industrial-counter"),44);return {};
        }
        const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
        if(!G.Aboard())return Fail(TEXT("walking return reaches own ship"));WalkVerified=true;Stage=47;return {};
    }
    if(Stage==45){if(!Press(Pilot,EKeys::E)||!G.StationService.IsEmpty())return Fail(TEXT("E leaves counter to walking"));Leg=0;WalkStart=FPlatformTime::Seconds();Stage=46;return {};}
    if((Stage==14&&!Industrial497)||Stage==47){
''',1)
    t=t.replace('Stage==15||Stage==19){','Stage==15||Stage==19||Stage==31||Stage==42||Stage==44){',1)
    t=t.replace('{"fixedObserver",Stage==13}','{"fixedObserver",Stage==13||Stage==31}',1)
    changes[p]=t.encode()
    p=L/'Tools/Session370/capture.py';t=p.read_text('utf8')
    t=t.replace('def campaign_flags(version):',"def campaign_flags(version):\n    if version == 497:\n        return ['-WayfarerInterstellar492','-WayfarerDisplay494','-WayfarerIndustrial497']",1)
    t=t.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Review496/normal').resolve(): (497, 'Review496'),",1)
    t=t.replace('normal_version==494','normal_version in (494,497)')
    changes[p]=t.encode()
    p=L/'Tools/UI298/release.py';t=p.read_text('utf8')
    anchor='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
    assert t.count(anchor)==1
    t=t.replace(anchor,'''    if version>=497:
        industrial=read(E/'Review496/asset-integration.json')
        for name,digest in {**industrial['assets'],**industrial['data']}.items():
            rel=Path(name)
            assert (rel.parts[:2]==('Content','Industrial495') or rel.as_posix()=='Content/Wayfarer/Runtime/Manufacturing/SM_JumpCore.uasset') and '..' not in rel.parts
            assert sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Industrial495")\\n+DirectoriesToAlwaysStageAsUFS=(Path="Industrial495/Data")\\n'

'''+anchor,1)
    changes[p]=t.encode()
    rows=[]
    for p,data in changes.items():
        b=E/'release-before'/p.relative_to(L);assert not b.exists();b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(p.read_bytes())
        before=sha(p);p.write_bytes(data);rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=before,afterSHA256=sha(p),rollback=str(b)))
    write(E/'release-integration.json',dict(files=rows))
    print('Added three bounded industrial views and walked counter route; prior gameplay rules unchanged.')

if __name__=='__main__':main()
