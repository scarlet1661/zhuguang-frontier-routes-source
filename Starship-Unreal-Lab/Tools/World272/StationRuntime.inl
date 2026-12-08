// Isolated Shipping fixture: production lifecycle, actual async frames and saves.
Map StationRuntime271(AWayfarerGameRuntime& R)
{
    struct FState {bool Started=false,Pending=false;int Port=0,Step=0,Warm=0,Frames=0,Arrivals=0;List Images,Loading;};
    static FState T;
    auto& G=*R.Game;auto& P=*R.Player;
    auto PC=Cast<APlayerController>(P.GetController());
    auto HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    auto Result=[&](){return Make({{"passed",Passed},{"actualPlayerViewport",true},{"images",T.Images},{"loadingSamples",T.Loading},{"normalLifecycle",true},{"naturalArrivals",T.Arrivals},{"humanHandlingVerified",false}});};
    if(!T.Started){
        T.Started=true;
        if(!Check(TEXT("existing enter-game Slate action"),HUD&&HUD->ClickAuditButton(TEXT("进入游戏"))))return Result();
        FString Text;
        if(!Check(TEXT("read cooked runtime manifest"),FFileHelper::LoadFileToString(Text,*(FPaths::ProjectContentDir()/TEXT("World271Fixture/runtime-manifest.json")))))return Result();
        if(!Check(TEXT("enable actual runtime lifecycle"),R.Stations->EnableNearStationsCandidate(Parse(Text))))return Result();
        P.SetActorTickEnabled(false);P.GetCharacterMovement()->DisableMovement();P.SetExternal(true);G.SetPresentationView(true,false);
        if(Phase==34){
            FString Expected;FFileHelper::LoadFileToString(Expected,*(Directory/TEXT("world271-state.json")));
            Check(TEXT("independent process restored exact campaign"),Expected==Json(G.Session.Data())&&G.Session.Dock()==TEXT("relay")&&G.Session.Stage()==TEXT("settled"));
        }
    }
    auto Near=R.Stations->NearStationsCandidate();
    if(!Check(TEXT("runtime candidate exists"),Near!=nullptr))return Result();
    if(!Passed)return Result();
    if(++T.Frames>12000){Check(TEXT("bounded async full-trip fixture"),false);return Result();}
    const FString Port=Phase==34||T.Port==1?TEXT("relay"):TEXT("meadow");
    auto Failures=[&](){auto A0=Near->Audit();for(auto V:A(A0,"groups"))if(!S(V->AsObject(),"failure").IsEmpty())return true;return false;};
    // Yield to the real engine between short simulation batches. No synchronous
    // asset loads, FlushAsyncLoading, teleporting or manually spawned station meshes.
    auto Step=[&](){
        const bool WasStellar=G.Flight.State.StellarTransfer.IsValid();
        R.Simulate(.1f);P.UpdateOrbit(.1f);
        if(WasStellar&&!G.Flight.State.StellarTransfer){
            ++T.Arrivals;
            Check(TEXT("natural arrival retains navigator without manual-takeover notice"),G.Flight.Cruise&&G.Message==G.Flight.Notice&&!G.Message.Contains(TEXT("手动")));
        }
    };
    auto Ready=[&](){auto A0=Near->Audit();return I(A0,"contacts")== (Port==TEXT("meadow")?104:128)&&I(A0,"visible")>0;};
    auto Pose=[&](bool Front){
        P.UpdateOrbit();
        if(Front){TArray<USceneComponent*> Cs;R.Stations->GetComponents(Cs);for(auto C:Cs)if(C->GetName()==TEXT("WorldFrame")){
            const auto X=C->GetComponentTransform();const auto Centre=AWayfarerWorld::Port(Port);
            const auto Eye=X.TransformPosition(Centre+FVector(14500,-1400,3900));
            const auto Aim=X.TransformPosition(Centre+FVector(4000,0,2730));P.Camera->SetWorldLocationAndRotation(Eye,(Aim-Eye).Rotation());break;
        }}
        if(PC)PC->PlayerCameraManager->UpdateCamera(0);
    };
    auto Capture=[&](bool Front){
        Pose(Front);++T.Warm;
        const FString Name=FString::Printf(TEXT("stations271-%d-%d-%d.png"),Phase,T.Port,T.Step);const FString Path=Directory/Name;
        if(T.Warm==65){
            auto A0=Near->Audit();
            Check(TEXT("cooked native contacts and complete visuals active"),Ready());
            Check(TEXT("camera outside blocking geometry"),!P.OrbitStartPenetrating);
            T.Images.Add(V(Make({{"file",Name},{"port",Port},{"step",T.Step},{"diagnostic",Front},{"distanceM",G.Flight.Distance()},{"stage",G.Session.Stage()},{"notice",G.Message},{"navigator",G.Flight.Cruise},{"lifecycle",A0}})).Data);
            FScreenshotRequest::RequestScreenshot(Path,true,false);T.Pending=true;
        }
        if(T.Pending&&IFileManager::Get().FileSize(*Path)>1024){ShotPath=Path;T.Pending=false;T.Warm=0;return true;}
        if(T.Warm>320)Check(TEXT("bounded player capture"),false);
        return false;
    };
    if(Phase==34){
        if(!Ready()){Step();return nullptr;}
        if(Capture(true))return Result();return nullptr;
    }
    if(T.Step==0){
        if(G.Session.Stage()==TEXT("settled"))R.Execute(TEXT("act:next"));
        R.Execute(TEXT("port:")+Port);R.Execute(TEXT("order:bulk"));R.Execute(TEXT("act:accept"));R.Execute(TEXT("act:load"));T.Step=1;
    }
    if(T.Step==1){
        for(int I0=0;I0<32&&G.Cargo.Busy();++I0)Step();
        if(G.Cargo.Busy())return nullptr;
        Check(TEXT("normal load completed"),G.Session.Stage()==TEXT("rendezvous"));
        P.EnableFlightCameraCandidate(false);Check(TEXT("bound C starts navigator"),Press(P,EKeys::C)&&G.Flight.Cruise);T.Step=2;
    }
    if(T.Step==2||T.Step==3){
        const float Limit=T.Step==2?181.f:96.f;
        auto Reached=[&](){return !G.Flight.State.StellarTransfer&&G.LocalSceneContext()==Port&&G.Flight.Distance()<Limit&&G.Flight.Distance()>10;};
        if(!Reached()){
            for(int I0=0;I0<32&&!Reached();++I0){Step();if(Failures()||G.Flight.SaveFailed)break;}
            if(T.Loading.Num()<240)T.Loading.Add(V(Near->Audit()).Data);
            if(Failures()||G.Flight.SaveFailed){Check(TEXT("no async admission or save failure"),false);return Result();}
            if(!Reached())return nullptr;
        }
        if(Capture(false)){++T.Step;if(T.Step==3)P.EnableFlightCameraCandidate(true);}return nullptr;
    }
    if(T.Step==4){
        for(int I0=0;I0<32&&G.Session.Dock()!=Port;++I0)Step();
        if(G.Session.Dock()!=Port)return nullptr;
        if(T.Warm==0){Check(TEXT("actual navigator berth alignment"),G.Flight.Distance()<.05);P.EnableFlightCameraCandidate(false);}
        if(Capture(false)){R.Execute(TEXT("act:deliver"));T.Step=5;}return nullptr;
    }
    if(T.Step==5){
        if(T.Warm==0)for(int I0=0;I0<12&&G.Cargo.Busy();++I0)Step();
        if(Capture(false)){T.Step=6;}return nullptr;
    }
    if(T.Step==6){
        for(int I0=0;I0<32&&G.Cargo.Busy();++I0)Step();
        if(G.Cargo.Busy())return nullptr;
        if(T.Warm==0)Check(TEXT("unload and settlement"),G.Session.Stage()==TEXT("settled"));
        if(Capture(true)){
            if(++T.Port==2){
                Check(TEXT("both stellar arrivals checked"),T.Arrivals==2);
                Check(TEXT("persist exact reopen checkpoint"),G.PrepareExit()&&FFileHelper::SaveStringToFile(Json(G.Session.Data()),*(Directory/TEXT("world271-state.json"))));return Result();
            }T.Step=0;
        }return nullptr;
    }
    return nullptr;
}
