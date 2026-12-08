    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {
        static TOptional<FWayfarerFlight> Entry;
        static FVector Start;
        static FQuat Basis;
        static const bool Wide=FPlatformMisc::GetEnvironmentVariable(TEXT("WF_ATTITUDE926_WIDE"))==TEXT("1");
        static int Take=Wide?2:0,Index=0;
        static const TCHAR* Names[]={TEXT("pitch-up"),TEXT("pitch-down"),TEXT("roll-left"),TEXT("roll-right"),TEXT("barrel-right"),TEXT("barrel-left")};
        const bool Pitch=Take<2, Barrel=Take>=4;
        const int FramesInTake=Pitch?36:Barrel?89:93;
        const int T=2*Index;
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume isolated K01 profile")))return Result(false);
            Loaded=Clone(G.Session.Data());G.ClosePanel();Pilot.SetExternal(true);G.SetPresentationView(true,Pilot.Seated);
            Pilot.SetActorTickEnabled(false);
            if(!Need(G.Started && G.Session.Dock()==TEXT("haven") && !R.VesselPlayerRoot.IsValid(),TEXT("normal K01 entry")))return Result(false);
            Entry=G.Flight;R.Ship->SetDocked(false,true);R.Ship->SetLanding(false,true);ActionsDone=true;
        }
        auto& F=G.Flight;
        if(!Warm){
            if(!Index){
                F=Entry.GetValue();F.State.Dock.Empty();F.State.SceneContext=TEXT("haven");
                F.State.Position=FWayfarerFlight::Port(TEXT("haven"))+FVector3f(0.f,11.f,-92.f);
                F.State.Yaw=PI;F.State.Pitch=F.State.Roll=0.f;F.Cruise=F.Docking=false;F.StopReason.Empty();
                Start=G.NavigationPosition();Basis=G.NavigationRotation();
            }
            for(int K=Index?T-1:0;K<=T;++K){
                auto Down=[&](const FKey& Key){
                    if(Key==EKeys::Up)return Take==0 && K>=4 && K<42;
                    if(Key==EKeys::Down)return Take==1 && K>=4 && K<42;
                    if(Key==EKeys::W)return Barrel && K>=1 && K<=6;
                    if(Key==EKeys::LeftShift)return Barrel && K>=14 && K<=17;
                    if(Key==EKeys::Period||Key==EKeys::Comma){
                        const bool Right=Take==3||Take==4;
                        return !Pitch && Key==(Right?EKeys::Period:EKeys::Comma) && (Barrel?(K>=14&&K<=17):(K>=4&&K<154));
                    }
                    return false;
                };
                const auto Move=R.TranslationKeys(Down);
                const FVector3f Manual(0,int(Down(EKeys::Up))-int(Down(EKeys::Down)),int(Down(EKeys::W)));
                R.Simulate(.02f,Manual,Move.Y,Move.X,R.RollKeys(Down));
            }
        }
        const FVector Shift=Basis.UnrotateVector(G.NavigationPosition()-Start);
        const FQuat Body=G.NavigationRotation();
        // In this client the ship is the render origin. Invert navigation for a station-fixed camera.
        FVector Camera(-3300,-680,650),Target(220,0,80);
        if(Wide){Camera=FVector(-4000,-800,710);Target=FVector(150,0,-120);}
        if(Pitch){Camera=FVector(-1620,-2350,470);Target=FVector(0,0,90);}
        const FVector Eye=Body.UnrotateVector(Basis.RotateVector(Camera-Shift));
        const FQuat View=Body.Inverse()*Basis*(Target-Camera).Rotation().Quaternion();
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Eye,View);Pilot.Camera->SetFieldOfView(Pitch?61:Wide?69:63);
        PC->PlayerCameraManager->UpdateCamera(0);R.UpdateFlightVisuals(0);
        if(++Warm<(Index==0?30:2))return {};
        if(!Pending){
            if(!Need(R.FlightVisuals && R.VesselStowed() && F.StopReason.IsEmpty(),TEXT("clear accepted flight pose")))return Result(false);
            List Active;int Cones=0;TArray<UStaticMeshComponent*> Cs;R.FlightVisuals->GetComponents(Cs);
            for(auto* C:Cs)if(C->IsVisible()){
                if(C->ComponentHasTag(TEXT("ManeuverCone")))++Cones;
                if(C->ComponentHasTag(TEXT("ManeuverCard")))Active.Add(V(C->ComponentTags[0].ToString()).Data);
            }
            if(!Need(Cones==Active.Num(),TEXT("matching active card and cone count")))return Result(false);
            if(!Need(FMath::IsNearlyEqual(FWayfarerSession::FlightFrom(Make({{"flight",FWayfarerSession::FlightData(F.State)}})).Roll,F.State.Roll,.0001f),TEXT("isolated roll pose serializes")))return Result(false);
            int W,H;PC->GetViewportSize(W,H);
            Name=FString::Printf(TEXT("%s-%03d.png"),Names[Take],Index);
            Images.Add(V(Make({{"file",Name},{"step",T},{"active",Active},{"roll",F.State.Roll},{"pitch",F.State.Pitch},
                {"momentPitch",F.AttitudeJets.X},{"momentRoll",F.AttitudeJets.Y},{"side",F.ManeuverOrder.X},{"heave",F.ManeuverOrder.Y},
                {"shift",Array({Shift.X,Shift.Y,Shift.Z})},{"camera",Camera.ToString()},{"aim",Target.ToString()},{"height",H}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,false,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("screenshot flush"));return Result(false);}
        Pending=false;Warm=0;
        if(++Index>=FramesInTake){Index=0;if(++Take==6){
            F=Entry.GetValue();auto M=Result(true);Set(M,"normalEntry",true);Set(M,"syntheticCargoLayout",false);return M;
        }}
        return {};
    }

