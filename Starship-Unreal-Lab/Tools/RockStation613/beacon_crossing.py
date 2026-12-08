"""Capture only the moving C03 cockpit at each lamp cutoff. Reuse the isolated 668 cook."""
import sys
from review666 import game, out, seed
from candidate_review import observe_stop_request

study=out/'crossing'
source=game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'


def edit(name,raw):
    text=raw.decode('utf8')
    start=text.index('    if(Frame==4)')
    end=text.rindex('\n}')
    body=r'''
    if(G.LocalSceneContext()!=TEXT("belt_mine"))return {};
    if(G.Session.Dock()==TEXT("belt_mine")){
        Visited=true;
        return End(Images.Num()==12,TEXT("crossed both mine lamp thresholds"));
    }
    if(Body.Size()>50000)return {};
    PC->SetControlRotation(R.VesselPlayerRoot->GetComponentRotation());
    Sync();PC->PlayerCameraManager->UpdateCamera(0);
    FVector Eye;FRotator Rot;PC->GetPlayerViewPoint(Eye,Rot);
    static int Next[2]={0,0};
    const double Gates[]={315,305,301,299,295,285};
    for(auto C:NearLights){
        const int I=C->ComponentTags.Contains(TEXT("belt_mine/reuse05/near"))?1:0;
        auto Far=CastChecked<UStaticMeshComponent>(C->GetAttachParent());
        const double Metres=FVector::Distance(Eye,Far->Bounds.Origin)*.01;
        if(Next[I]==6||Metres>Gates[Next[I]])continue;
        auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
        if(!VC||!VC->Viewport||Pilot.External||!Pilot.Seated)return End(false,TEXT("expected C03 cockpit"));
        FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
        if(!LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport))return End(false,TEXT("missing scene view"));
        File=FString::Printf(TEXT("reuse0%d-%02d.png"),I+4,Next[I]++);
        Images.Add(V(Make({{"file",File},{"seconds",Time},{"metres",Metres},{"camera",Eye.ToString()},
            {"siteCameraCm",ST.InverseTransformPosition(Eye).ToString()},{"siteRoot",ST.ToString()},
            {"rotation",Rot.ToString()},{"fov",Pilot.Camera->FieldOfView}})).Data);
        ShotPath=Directory/File;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
        break;
    }
    return {};'''
    return (text[:start].replace('const bool BeaconReview=FParse::Param(FCommandLine::Get(),TEXT("WayfarerBeacon666"));','const bool BeaconReview=true;')+body+text[end:]).encode()


if __name__=='__main__':
    observe_stop_request()
    build=study/'build'
    if sys.argv[1]=='build':
        sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
        import flight_audit
        flight_audit.OUT=build
        build.mkdir(exist_ok=True,parents=True)
        flight_audit.build(prepare=lambda:None,audit=source/'WayfarerPatch323Audit.inl',
            edit_names={'WayfarerCavern613Audit.inl'},edit_source=edit,marker='crossed both mine lamp thresholds')
    else:
        binary=build/game.exe.name
        assert game.digest(binary)==game.read(build/'build.json')['sha']
        height=int(sys.argv[1])
        game.capture('Cavern615',binary=binary,folder=study/str(height),height=height,
            base_version=668,base_content_only=True,seed=seed)
