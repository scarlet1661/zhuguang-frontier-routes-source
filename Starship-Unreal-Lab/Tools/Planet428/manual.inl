    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("actual full game map"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto Runtime=Cast<AWayfarerGameRuntime>(*I))R=Runtime;}
    if(!Check(TEXT("map contains runtime"),R!=nullptr))return Finish();R->FixtureDirectory=FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_FIXTURE"))+TEXT("_manual");
    const bool ArrivalOnly=FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_MANUAL_ARRIVAL_ONLY"))==TEXT("1");
    if(!ArrivalOnly){
        FString Raw;FFileHelper::LoadFileToString(Raw,*(R->FixtureDirectory/TEXT("seed-raw.json")));
        auto Seed=Parse(Raw);auto Store=FWayfarerSaveStore::Fixture(R->FixtureDirectory);Store->Load();
        if(!Check(TEXT("raw synthetic seed persisted through the real envelope"),FWayfarerSession::Valid(Seed)&&Store->Persist(Seed)))return Finish();
    }
    if(!Check(TEXT("synthetic campaign loaded through actual store"),R->Initialize([](int Lo,int){return Lo==0?99:18;})))return Finish();
    ON_SCOPE_EXIT{R->Game.Reset();R->Save.Reset();};
    auto Pilot=W->SpawnActor<AWayfarerCharacter>();Pilot->SetActorTickEnabled(false);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(Pilot);R->AttachPlayer(Pilot);
    ON_SCOPE_EXIT{Pilot->Runtime=nullptr;};
    auto Configure=[&](){auto& G=*R->Game;G.StellarEnabled=true;G.Session.SmoothFlightCandidate=true;G.Resume();G.SetPresentationView(true,false);G.Feet=FVector3f(1.3,.08,1.4);Pilot->SetExternal(true);};
    Configure();if(!Check(TEXT("planetary surface enabled"),R->Stations->EnablePlanetSurfaceCandidate()))return Finish();
    if(ArrivalOnly){
        Check(TEXT("exact previous offroute flight reached colony"),R->Game->Session.Dock()==TEXT("agri_surface"));
        const auto Saved=Json(R->Game->Session.Data());
        for(int I=0;I<200&&!R->Ship->BoardingReady()&&!R->Game->Flight.SaveFailed;++I)R->Simulate(.1f);
        Check(TEXT("saved landing opens original boarding mechanisms without changing campaign"),
            R->Ship->BoardingReady()&&!R->Game->Flight.SaveFailed&&Saved==Json(R->Game->Session.Data()));
        Set(Stats,"finalState",Clone(R->Game->Session.Data()));Set(Stats,"arrivalOnly",true);return Finish();
    }
    auto Clearance=R->Game->StellarClearance;
    WFTransit::FPlan Plan;WFTransit::FState State;
    auto Sample=[&](const TCHAR* Label){const auto Space=WFFlightSpace::Read(*R->Game);const auto& Body=*WFPlanetSurface::Find(TEXT("agri_world"));
        Set(Stats,TCHAR_TO_UTF8(Label),Make({{"heightMetres",WFPlanetSurface::Sample(Body,Space.ShipSystemMetres).AltitudeMetres},
            {"fromPortMetres",(Space.ShipSystemMetres-WFStellar::Find(TEXT("agri_surface"))->Frame.Origin).Size()},
            {"position",Array({Space.ShipSystemMetres.X,Space.ShipSystemMetres.Y,Space.ShipSystemMetres.Z})},{"terrain",R->Stations->PlanetSurfaceCandidate()->Inspect()}}));};
    const bool Departed=R->Game->ChooseDestination(TEXT("agri_surface"))&&R->Game->Travel();
    Set(Stats,"departure",Make({{"passed",Departed},{"message",R->Game->Message},{"campaign",Clone(R->Game->Session.Data())}}));
    if(!Check(TEXT("normal navigation starts to colony"),Departed))return Finish();
    bool Reached=false;
    for(int I=0;I<9000&&!Reached&&!R->Game->Flight.SaveFailed;++I){R->Simulate(.1f);
        const auto Space=WFFlightSpace::Read(*R->Game);
        Reached=R->Game->StellarSample(Plan,State)&&State.Elapsed>Plan.EscapeSeconds+Plan.Route.Duration()&&
            WFPlanetSurface::Sample(*WFPlanetSurface::Find(TEXT("agri_world")),Space.ShipSystemMetres).AltitudeMetres<30000.;
    }
    if(!Check(TEXT("real route reaches atmospheric manual handoff"),Reached&&!R->Game->Flight.SaveFailed))return Finish();
    R->Game->Stop();for(int I=0;I<30;++I)R->Simulate(.1f);
    if(!Check(TEXT("normal X stops smoothly above ground"),R->Game->StellarSample(Plan,State)&&State.Smooth&&State.Smooth->Mode==WFSmoothFlight::EMode::Manual))return Finish();
    const auto Start=WFFlightSpace::Read(*R->Game).ShipSystemMetres;const double Elapsed=State.Elapsed;
    Sample(TEXT("manualStart"));
    for(int I=0;I<20;++I)R->Simulate(.1f,FVector3f(1,0,0));
    for(int I=0;I<2000&&!R->Game->Flight.SaveFailed;++I)R->Simulate(.1f,FVector3f(0,0,1));
    const auto End=WFFlightSpace::Read(*R->Game).ShipSystemMetres;Sample(TEXT("manualEnd"));
    if(!Check(TEXT("manual flight travels beyond the old 18km scene domain on real curved surface"),
        !R->Game->Flight.SaveFailed&&R->Game->StellarSample(Plan,State)&&State.Elapsed==Elapsed&&(End-Start).Size()>20000.&&B(R->Stations->PlanetSurfaceCandidate()->Inspect(),"visible")))return Finish();
    R->Game->Pause();const auto Paused=Json(R->Game->Session.Data());for(int I=0;I<20;++I)R->Simulate(.1f,FVector3f(1,0,1));
    Check(TEXT("pause freezes astronomical campaign"),Paused==Json(R->Game->Session.Data()));R->Game->Resume();
    if(!Check(TEXT("off-route checkpoint writes through real save store"),R->Game->PrepareExit()))return Finish();
    const auto Saved=Clone(R->Game->Session.Data());const auto Position=R->Game->NavigationPosition();const auto Rotation=R->Game->NavigationRotation();
    R->Game.Reset();auto Loaded=R->Save->Load();
    R->Game=MakeUnique<FWayfarerGameplay>(Loaded,R->Cargo->Model,[&](const Map& Data){return R->Save->Persist(Data);},[](int Lo,int){return Lo==0?99:18;});
    R->Game->StellarClearance=Clearance;Configure();R->ConfigureSurfaceNavigation();
    Check(TEXT("reopened off-route position attitude cargo and credits match"),Equal(V(Saved).Data,V(Loaded).Data)&&Position.Equals(R->Game->NavigationPosition(),.01)&&Rotation.Equals(R->Game->NavigationRotation(),1.e-7));
    if(!Check(TEXT("normal C requests a safe return to original route"),R->Game->Travel()))return Finish();
    for(int I=0;I<15000&&R->Game->Flight.State.Dock.IsEmpty()&&!R->Game->Flight.SaveFailed;++I)R->Simulate(.1f);
    // Dock commits first; existing door/ladder mechanisms complete afterwards.
    for(int I=0;I<200&&!R->Ship->BoardingReady()&&!R->Game->Flight.SaveFailed;++I)R->Simulate(.1f);
    Sample(TEXT("returned"));Set(Stats,"notice",R->Game->Message);
    Check(TEXT("rejoin completes original colony landing and boarding mechanisms"),!R->Game->Flight.SaveFailed&&R->Game->Session.Dock()==TEXT("agri_surface")&&R->Ship->BoardingReady());
    return Finish();
