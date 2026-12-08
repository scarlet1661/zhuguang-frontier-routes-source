// Fixed synthetic Shipping journey. One simulation step per real engine frame.
// No OS input, time dilation, direct candidate setters or stage teleports.
Map FlightRuntime275(AWayfarerGameRuntime& R)
{
    struct FState {bool Started=false,Pending=false;int Step=0,Frames=0;double Time=0,At=0,ViewAt=0,PhaseAt=0;FString PendingPath,LastPhase;List Images,Samples;TSet<FString> Captured;};
    static FState T;
    auto& G=*R.Game;auto& P=*R.Player;
    auto PC=Cast<APlayerController>(P.GetController());auto HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    auto Result=[&](){return Make({{"passed",Passed},{"actualPlayerViewport",true},{"normalFrameDelta",true},{"simulatedSeconds",T.Time},{"frames",T.Frames},{"images",T.Images},{"samples",T.Samples},{"humanHandlingVerified",false}});};
    if(!T.Started){
        T.Started=true;
        if(!Check(TEXT("normal profile enabled continuous routes and chase"),G.Session.SmoothFlightCandidate&&P.FlightCameraCandidate))return Result();
        if(!Check(TEXT("enter game through existing Slate action"),HUD&&HUD->ClickAuditButton(TEXT("进入游戏"))))return Result();
        // Only place the synthetic observer in the real seat, once. Subsequent
        // cockpit/exterior switches use the player's bound V delegate.
        P.SetActorTickEnabled(false);P.SetExternal(false);
        P.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);P.ToggleSeat();
        G.SetPresentationView(P.External,P.Seated);R.RefreshInput();
        if(!Check(TEXT("synthetic player seated"),P.Seated&&!P.External))return Result();
        if(Phase==35){R.Execute(TEXT("port:relay"));R.Execute(TEXT("order:bulk"));R.Execute(TEXT("act:accept"));R.Execute(TEXT("act:load"));}
        else{
            FString Expected;FFileHelper::LoadFileToString(Expected,*(Directory/TEXT("flight275-state.json")));
            if(!Check(TEXT("separate process restores exact in-flight campaign"),Expected==Json(G.Session.Data())&&G.Flight.State.StellarTransfer.IsValid()))return Result();
            Check(TEXT("X uses existing stop delegate"),Press(P,EKeys::X));
        }
    }
    if(!Passed)return Result();
    const float Dt=R.GetWorld()->GetDeltaSeconds();
    if(!FMath::IsFinite(Dt)||Dt<=0||Dt>5){Check(TEXT("valid actual frame delta"),false);return Result();}
    T.Time+=Dt;++T.Frames;
    if(T.Time>720){Check(TEXT("bounded normal-time journey"),false);return Result();}
    FVector3f Manual=Phase==36&&T.Step==1?FVector3f(.2f,.1f,1.f):FVector3f::ZeroVector;
    G.SetPresentationView(P.External,P.Seated);R.Simulate(Dt,Manual,0);
    if(R.Cabin)R.Cabin->Apply(G,FMath::Min(Dt,.1f),R.Ship?R.Ship->GetExtension():-1);
    R.RefreshInput();P.UpdateOrbit(Dt);if(PC)PC->PlayerCameraManager->UpdateCamera(Dt);
    if(G.Flight.SaveFailed){Check(TEXT("normal journey has no unexpected save failure"),false);return Result();}
    const auto Snapshot=G.TransitPresentation();
    if(Snapshot.Phase!=T.LastPhase){T.LastPhase=Snapshot.Phase;T.PhaseAt=T.Time;}
    if(T.Frames%60==0)T.Samples.Add(V(Make({{"time",T.Time},{"phase",Snapshot.Phase},{"view",P.External?"external":"cockpit"},{"camera",Array({P.Camera->GetComponentLocation().X,P.Camera->GetComponentLocation().Y,P.Camera->GetComponentLocation().Z})},{"startPenetrating",P.OrbitStartPenetrating},{"dock",G.Session.Dock()}})).Data);
    if(T.Pending&&IFileManager::Get().FileSize(*T.PendingPath)>1024){ShotPath=T.PendingPath;T.Pending=false;}
    const FString Label=Snapshot.Phase+TEXT("-")+(P.External?TEXT("external"):TEXT("cockpit"))+FString::Printf(TEXT("-%d"),T.Step);
    if(!T.Pending&&!T.Captured.Contains(Label)&&T.Time>2&&T.Time-T.ViewAt>.5&&T.Time-T.PhaseAt>.5){
        T.Captured.Add(Label);const FString Name=FString::Printf(TEXT("flight275-%d-%02d.png"),Phase,T.Images.Num());T.PendingPath=Directory/Name;
        T.Images.Add(V(Make({{"file",Name},{"phase",Snapshot.Phase},{"step",T.Step},{"time",T.Time},{"external",P.External},{"seated",P.Seated},{"diagnostic",false}})).Data);
        FScreenshotRequest::RequestScreenshot(T.PendingPath,true,false);T.Pending=true;
    }
    if(!T.Pending&&T.Time-T.ViewAt>6&&!G.Blocked()&&G.Panel.IsEmpty()){
        const bool Was=P.External;Check(TEXT("V toggles existing first and third person"),Press(P,EKeys::V)&&P.External!=Was);T.ViewAt=T.Time;
    }
    if(Phase==35){
        if(T.Step==0&&!G.Cargo.Busy()){
            Check(TEXT("load completes before normal C departure"),G.Session.Stage()==TEXT("rendezvous")&&Press(P,EKeys::C)&&G.Flight.Cruise);T.Step=1;
        }
        if(T.Step==1&&Snapshot.Phase==TEXT("cruise")){
            WFTransit::FPlan Plan;WFTransit::FState State;
            Check(TEXT("normal start admitted saved continuous route"),G.StellarSample(Plan,State)&&Plan.Smooth.IsValid());T.At=T.Time;T.Step=2;
        }
        if(T.Step==2&&T.Time-T.At>15&&!T.Pending){
            Check(TEXT("mid-flight save checkpoint"),G.PrepareExit()&&FFileHelper::SaveStringToFile(Json(G.Session.Data()),*(Directory/TEXT("flight275-state.json"))));return Result();
        }
    }else{
        WFTransit::FPlan Plan;WFTransit::FState State;const bool Stellar=G.StellarSample(Plan,State);
        if(T.Step==0&&Stellar&&State.Smooth&&State.Smooth->Mode==WFSmoothFlight::EMode::Manual){T.Step=1;T.At=T.Time;}
        if(T.Step==1&&T.Time-T.At>2){Check(TEXT("C resumes after actual manual displacement"),Press(P,EKeys::C));T.Step=2;}
        if(T.Step==2&&G.Session.Dock()==TEXT("relay")){Check(TEXT("normal route docks at destination"),G.Flight.Distance()<.05);R.Execute(TEXT("act:deliver"));T.Step=3;}
        if(T.Step==3&&!G.Cargo.Busy()&&!T.Pending){Check(TEXT("complete freight settlement after in-flight process reopen"),G.Session.Stage()==TEXT("settled"));return Result();}
    }
    return Passed?nullptr:Result();
}
