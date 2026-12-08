// MAIN428 test host only. Actual navigation and map, fixed observer for art review.
Map Terminal372(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images;static Map AtDock;
    const TCHAR* Sites[]={TEXT("outer_hub"),TEXT("belt_mine"),TEXT("silent_relay")};
    const auto Id=Sites[Step/2];const bool Overview=Step%2!=0;
    const FString Name=FString(Id)+(Overview?TEXT("-overview"):TEXT("-arrival"));
    auto End=[&](bool OK){return Make({{"passed",OK},{"samples",Images},{"testOnly",true},{"installed",false},
        {"fixedObserver",true},{"simulationAccelerated",true},{"manualHelmTest",false},{"finalState",Clone(G.Session.Data())}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    auto Until=[&](TFunctionRef<bool()> Reached){
        for(int J=0;J<32000&&!Reached()&&!G.Flight.SaveFailed;++J){
            R.Simulate(.05f);const auto Encounter=WFSecurity::Phase(G.Session.Data());
            if(Encounter==TEXT("decision"))R.Execute(TEXT("encounter:escape"));
            if(Encounter==TEXT("await"))R.Execute(TEXT("travel"));
        }return Reached()&&!G.Flight.SaveFailed;
    };
    if(!ActionsDone){
        if(Phase!=108||R.FixtureDirectory.IsEmpty())return Fail(TEXT("planet428 isolated visual fixture only"));
        FString Raw;if(!FFileHelper::LoadFileToString(Raw,*(Directory/TEXT("outer-assembly.json")))||!R.Stations->EnableOuterArtCandidate(Parse(Raw)))return Fail(TEXT("reviewed 105 instances mount in actual client"));
        if(!HUD->ClickAuditButton(TEXT("title:resume")))return Fail(TEXT("ordinary title resumes independent campaign"));
        Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);G.SetPresentationView(true,false);G.ClosePanel();R.RefreshInput();
        ActionsDone=true;return {};
    }
    if(!Applied){
        if(!Overview){
            if(!G.ChooseDestination(Id)||!G.Travel()||!Until([&](){return G.Session.Dock()==Id&&R.Ship->BoardingReady();}))return Fail(TEXT("ordinary regional navigation reaches candidate docking pad"));
            AtDock=Clone(G.Session.Data());
        }
        const auto Art=R.Stations->AuditOuterArt();const int Expected=Step/2==0?41:32;
        if(I(Art,"instances")!=105||I(Art,"visible")!=Expected||I(Art,"contacts")!=Expected||!B(R.Stations->AuditStellarContext(),"passed"))return Fail(TEXT("only destination geometry and collision admitted"));
        Applied=true;Warm=0;
    }
    // Same two explicit observers across all sites. Not a claim about player camera feel.
    const FVector Eye=Overview?FVector(-50000,-38000,30000):FVector(-22000,-4000,5000);
    const FVector Target=Overview?FVector(0,14000,4000):FVector(0,12000,3000);
    Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);
    PC->PlayerCameraManager->UpdateCamera(0);R.UpdateFlightVisuals(0);
    if(!Equal(V(AtDock).Data,V(G.Session.Data()).Data))return Fail(TEXT("stationary render does not mutate synthetic state"));
    if(++Warm<90)return {};
    if(!Pending){
        Images.Add(V(Make({{"file",Name+TEXT(".png")},{"site",FString(Id)},{"camera",Eye.ToString()},
            {"rotation",(Target-Eye).Rotation().ToString()},{"fov",76},{"state",Clone(G.Session.Data())},{"art",R.Stations->AuditOuterArt()}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("candidate screenshot completion"));}
    if(++Step==6)return End(true);Applied=Pending=false;return {};
}
