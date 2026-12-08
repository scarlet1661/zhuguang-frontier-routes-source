// Ordinary executable: one independent departure, real navigation output, no synthetic thrust.
Map Plume479(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0,Ticks=0;static bool Pending=false,PausedVerified=false;
    static List Images;static FString Name;static Map Docked;
    auto End=[&](bool OK){return Make({{"passed",OK},{"normalEntry",ActionsDone},
        {"actualNavigationOutput",OK},{"pauseResume",PausedVerified},{"samples",Images},
        {"dockedPlumes",Docked},{"finalState",Clone(G.Session.Data())},
        {"simulationAccelerated",true},{"captureTimeHeld",true},{"manualHelmTest",false}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);
        G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);};
    auto MotorsMatch=[&](bool Powered){
        if(!R.FlightVisuals||!R.FlightVisuals->Ready)return false;
        const auto State=R.FlightVisuals->Inspect();const auto Motors=A(State,"motors");
        if(S(State,"plumeVessel")!=TEXT("snowowl_c03")||Motors.Num()!=2)return false;
        for(int I=0;I<2;++I){const double Expected=Powered?FMath::Clamp(G.Flight.MainDriveOrder*WFDriveDamage::Capacity(G.Session.Data(),I==1),0.,1.):0.;
            const auto M0=Motors[I]->AsObject();if(FMath::Abs(N(M0,"output")-Expected)>.00001||B(M0,"visible")!=(Expected>.0001)||B(M0,"coreDriven"))return false;}
        return true;
    };
    if(!ActionsDone){
        if(!HUD->ClickAuditButton(TEXT("title:resume"))||!R.VesselBinding||!R.VesselBinding->IsC03()||G.Session.Dock()!=TEXT("haven"))
            return Fail(TEXT("ordinary title loads independent C03 at haven"));
        G.ClosePanel();Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);Sync();R.RefreshInput();R.UpdateFlightVisuals(0);
        if(!MotorsMatch(false))return Fail(TEXT("ordinary docked C03 has two disabled plumes and no core emission"));
        Docked=R.FlightVisuals->Inspect();
        if(!Press(Pilot,EKeys::C))return Fail(TEXT("ordinary C command starts navigation"));
        ActionsDone=true;Stage=10;return {};
    }
    Sync();R.RefreshInput();
    if(G.Flight.SaveFailed||Ticks>=30000)return Fail(TEXT("short real navigation reaches conventional flight without failure"));
    if(Stage==10){
        bool Ready=false;
        for(int J=0;J<50&&!Ready;++J){R.Simulate(.02f);Pilot.UpdateOrbit(.02f);++Ticks;
            WFTransit::FPlan Plan;WFTransit::FState State;
            Ready=G.StellarSample(Plan,State)&&State.Smooth&&State.Smooth->Mode==WFSmoothFlight::EMode::Auto&&
                State.Elapsed>Plan.EscapeSeconds+Plan.Route.Duration()+.2&&G.Flight.MainDriveOrder>.1&&G.Session.Dock().IsEmpty();}
        if(!Ready)return {};
        Pilot.UpdateOrbit(.02f);R.UpdateFlightVisuals(0);
        if(Pilot.OrbitStartPenetrating||!MotorsMatch(true))return Fail(TEXT("ordinary conventional thrust drives visible C03 plumes"));
        Name=TEXT("navigation-rear");Stage=11;Warm=0;return {};
    }
    if(Stage==12){
        if(!Press(Pilot,EKeys::Escape)||!G.Blocked())return Fail(TEXT("ordinary Esc pauses navigation"));
        const double Clock=N(R.FlightVisuals->Inspect(),"driveClock");const auto Position=G.NavigationPosition();
        for(int I=0;I<5;++I){R.Simulate(.1f);R.UpdateFlightVisuals(.1f);}
        if(N(R.FlightVisuals->Inspect(),"driveClock")!=Clock||(G.NavigationPosition()-Position).Size()>.001)
            return Fail(TEXT("paused navigation and plume animation remain frozen"));
        if(!Press(Pilot,EKeys::Escape)||G.Blocked())return Fail(TEXT("ordinary Esc resumes navigation"));
        R.Simulate(.02f);Pilot.ApplyLookDelta(8,0,true);Pilot.UpdateOrbit(.02f);R.UpdateFlightVisuals(0);
        if(N(R.FlightVisuals->Inspect(),"driveClock")==Clock||!MotorsMatch(true))return Fail(TEXT("resumed animation follows actual thrust without replay"));
        PausedVerified=true;Name=TEXT("navigation-resumed-oblique");Stage=13;Warm=0;return {};
    }
    if(Stage==14)return End(true);
    if(Stage==11||Stage==13){
        Pilot.UpdateOrbit(0);R.UpdateFlightVisuals(0);
        if(++Warm<50)return {};
        if(!Pending){
            if(!MotorsMatch(true)||Pilot.OrbitStartPenetrating)return Fail(TEXT("capture keeps live normal output and collision-safe orbit"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(G.Session.Data())},
                {"plumes",R.FlightVisuals->Inspect()},{"mainDriveOrder",G.Flight.MainDriveOrder},
                {"camera",Pilot.Camera->GetComponentLocation().ToString()},{"rotation",Pilot.Camera->GetComponentRotation().ToString()},
                {"fov",Pilot.Camera->FieldOfView},{"speed",G.Flight.Speed},{"external",Pilot.External}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};return Fail(TEXT("planned ordinary flight screenshot completes"));}
        Pending=false;Warm=0;++Stage;
    }
    return {};
}
