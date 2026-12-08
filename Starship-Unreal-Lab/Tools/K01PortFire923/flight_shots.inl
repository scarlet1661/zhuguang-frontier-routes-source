    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {
        static FVector Start, SegmentStart;
        static bool Still=FPlatformMisc::GetEnvironmentVariable(TEXT("WF_PORT923_STILLS"))==TEXT("1");
        static decltype(G.Flight.State) Parked;
        if (!ActionsDone) {
            if (!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume isolated K01 profile"))) return Result(false);
            Loaded=Clone(G.Session.Data()); G.ClosePanel();
            Pilot.SetExternal(true); G.SetPresentationView(true,Pilot.Seated);
            Pilot.SetActorTickEnabled(false);
            if (!Need(G.Started && G.Session.Dock()==TEXT("haven") && !R.VesselPlayerRoot.IsValid(),TEXT("normal K01 entry"))) return Result(false);
            Parked=G.Flight.State;
            G.Flight.State.Dock.Empty();
            G.Flight.State.SceneContext=TEXT("haven");
            G.Flight.State.Position=FWayfarerFlight::Port(TEXT("haven"))+FVector3f(0,9,0);
            G.Flight.State.Yaw=0; G.Flight.State.Pitch=0; G.Flight.Cruise=false; G.Flight.Docking=false;
            R.Ship->SetDocked(false,true); R.Ship->SetLanding(false,true);
            Start=G.NavigationPosition();
            R.UpdateInterceptor();
            ActionsDone=true;
        }
        const int Per=Still ? 3 : 17, Direction=Step/Per, Local=Step%Per;
        const int Frame=Still ? (Local==0?0:Local==1?9:16) : Local;
        const FKey Keys[]={EKeys::SpaceBar,EKeys::LeftControl,EKeys::Left,EKeys::Right};
        const TCHAR* Labels[]={TEXT("up"),TEXT("down"),TEXT("left"),TEXT("right")};
        auto ProcessFrame=[&](int T){
            const auto Input=R.TranslationKeys([&](const FKey& Key){return T>=4 && T<=11 && Key==Keys[Direction];});
            R.Simulate(.02f,FVector3f::ZeroVector,Input.Y,Input.X);
        };
        if (!Warm) {
            if (Local==0) {
                // Each direction has a separate fixed hangar camera and flight starting altitude.
                const float Heights[]={11.f,4.2f,5.f,5.f};
                G.Flight.State.Position=FWayfarerFlight::Port(TEXT("haven"))+FVector3f(0,Heights[Direction],0);
                SegmentStart=G.NavigationPosition();
            }
            int First=Still ? (Local==0?0:Local==1?1:10) : Frame;
            for (int T=First;T<=Frame;++T) ProcessFrame(T);
        }
        const FVector Shift=G.NavigationPosition()-SegmentStart;
        FVector Cameras[]={FVector(330,-1750,-800),FVector(-140,-1350,1070),FVector(1630,1620,50),FVector(1630,-1620,50)};
        FVector Aims[]={FVector(-120,0,250),FVector(-170,0,-65),FVector(-180,-90,90),FVector(-180,90,90)};
        float Fovs[]={87,94,70,70};
        const FString Prefix=TEXT("WF_PORT923_")+FString(Labels[Direction]).ToUpper();
        FVector Override;
        if(Override.InitFromString(FPlatformMisc::GetEnvironmentVariable(*(Prefix+TEXT("_CAM")))))Cameras[Direction]=Override;
        if(Override.InitFromString(FPlatformMisc::GetEnvironmentVariable(*(Prefix+TEXT("_AIM")))))Aims[Direction]=Override;
        const FString FovOverride=FPlatformMisc::GetEnvironmentVariable(*(Prefix+TEXT("_FOV")));
        if(!FovOverride.IsEmpty())Fovs[Direction]=FCString::Atof(*FovOverride);
        const FVector Eye=Cameras[Direction]-Shift;
        const FRotator Angle=(Aims[Direction]-Cameras[Direction]).Rotation();
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle); Pilot.Camera->SetFieldOfView(Fovs[Direction]);
        PC->PlayerCameraManager->UpdateCamera(0);
        R.UpdateFlightVisuals(0);
        if (++Warm < (Local==0 ? 40 : Still ? 28 : 4)) return {};
        if (!Pending) {
            if (!Need(R.FlightVisuals && R.VesselStowed(),TEXT("flight renderer and retracted boarding gear ready"))) return Result(false);
            List Firing; int ConeCount=0; TArray<UStaticMeshComponent*> Parts; R.FlightVisuals->GetComponents(Parts);
            for (auto* C:Parts) if(C->IsVisible()) {
                if(C->ComponentHasTag(TEXT("ManeuverCone"))) ++ConeCount;
                if(C->ComponentHasTag(TEXT("ManeuverCard"))) Firing.Add(V(C->ComponentTags[0].ToString()).Data);
            }
            if (!Need(ConeCount==Firing.Num(),TEXT("matching cone and card counts"))) return Result(false);
            int W,H; PC->GetViewportSize(W,H);
            Name=FString::Printf(TEXT("%s-%02d.png"),Labels[Direction],Frame);
            Images.Add(V(Make({{"file",Name},{"active",Firing},{"shiftCm",Shift.ToString()},{"fromStartCm",(G.NavigationPosition()-Start).ToString()},
                {"stop",G.Flight.StopReason},{"camera",Eye.ToString()},{"rotation",Angle.ToString()},{"vpWidth",W},{"vpHeight",H}})).Data);
            ShotPath=Directory/Name; FScreenshotRequest::RequestScreenshot(ShotPath,false,false); Pending=true; return {};
        }
        if (IFileManager::Get().FileSize(*ShotPath)<=1024) { if(Warm<300)return {}; Need(false,TEXT("screenshot flush"));return Result(false); }
        Warm=0; Pending=false;
        if (++Step==4*Per) {
            G.Flight.State=Parked;
            auto M=Result(true); Set(M,"normalEntry",true); Set(M,"syntheticCargoLayout",false); return M;
        }
        return {};
    }


