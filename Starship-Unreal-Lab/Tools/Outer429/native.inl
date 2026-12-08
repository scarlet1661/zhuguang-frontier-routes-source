    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("ordinary complete game map"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerGameRuntime>(*I))R=P;}
    if(!Check(TEXT("map runtime exists"),R!=nullptr))return Finish();
    const auto Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF429_MODE"));
    R->FixtureDirectory=Root+TEXT("_outer");
    ON_SCOPE_EXIT{R->Game.Reset();R->Save.Reset();};
    if(Mode!=TEXT("reopen")){
        auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF429_SEED"))));
        auto Store=FWayfarerSaveStore::Fixture(R->FixtureDirectory);Store->Load();
        if(!Check(TEXT("synthetic original region seed encoded by actual save store"),FWayfarerSession::Valid(Seed)&&Store->Persist(Seed)))return Finish();
    }
    const bool Initialized=R->Initialize([](int Lo,int){return Lo==0?99:18;});
    if(Mode==TEXT("malformed")){
        Check(TEXT("invalid staged resource table fails ordinary startup with no partial scenery"),!Initialized&&!R->Game&&I(R->Stations->AuditOuterArt(),"instances")==0&&!R->StartupError.IsEmpty());return Finish();
    }
    if(!Check(TEXT("normal startup succeeds"),Initialized))return Finish();
    if(Mode==TEXT("disabled")){
        Check(TEXT("disabled profile retains original scenery and never enables planet candidate"),!B(R->Stations->AuditOuterArt(),"ready")&&!R->Stations->PlanetSurfaceCandidate());return Finish();
    }
    auto& G=*R->Game;auto& S0=G.Session;
    const auto Art=R->Stations->AuditOuterArt();
    if(!Check(TEXT("normal startup reads staged 105-instance table without test admission"),B(Art,"ready")&&!B(Art,"candidateOnly")&&I(Art,"instances")==105&&!R->Stations->PlanetSurfaceCandidate()))return Finish();
    Check(TEXT("reapplying startup cannot duplicate objects"),R->Stations->ConfigureOuterRegionArt()&&I(R->Stations->AuditOuterArt(),"instances")==105);
    const FString ExpectedPath=FPlatformMisc::GetEnvironmentVariable(TEXT("WF429_EXPECTED"));
    if(Mode==TEXT("reopen")){
        Check(TEXT("separate normal startup restores exact final campaign in new region"),Json(S0.Data())==Json(Parse(Read(ExpectedPath)))&&S0.Dock()==TEXT("outer_hub"));
        Check(TEXT("reopen restores only local site contact"),I(R->Stations->AuditOuterArt(),"visible")==41&&I(R->Stations->AuditOuterArt(),"contacts")==41&&B(R->Stations->AuditStellarContext(),"passed"));return Finish();
    }
    auto Pilot=W->SpawnActor<AWayfarerCharacter>();Pilot->SetActorTickEnabled(false);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(Pilot);R->AttachPlayer(Pilot);
    ON_SCOPE_EXIT{Pilot->Runtime=nullptr;};
    G.StellarEnabled=true;G.Session.SmoothFlightCandidate=true;G.Resume();G.SetPresentationView(true,false);G.Feet=FVector3f(1.3,.08,1.4);Pilot->SetExternal(true);
    auto Until=[&](TFunctionRef<bool()> Done){for(int J=0;J<32000&&!Done()&&!G.Flight.SaveFailed;++J){R->Simulate(.05f);const auto Phase=WFSecurity::Phase(S0.Data());if(Phase==TEXT("decision"))R->Execute(TEXT("encounter:escape"));if(Phase==TEXT("await"))R->Execute(TEXT("travel"));}return Done()&&!G.Flight.SaveFailed;};
    List Visits;
    for(const TCHAR* Site:{TEXT("outer_hub"),TEXT("belt_mine"),TEXT("silent_relay"),TEXT("outer_hub")}){
        if(!Check(FString(Site)+TEXT(" ordinary swept navigation reaches dock and opens original boarding machinery"),G.ChooseDestination(Site)&&G.Travel()&&Until([&](){return S0.Dock()==Site&&R->Ship->BoardingReady();})))return Finish();
        const auto Current=R->Stations->AuditOuterArt();const int Expected=FString(Site)==TEXT("outer_hub")?41:32;
        Check(FString(Site)+TEXT(" only matching scenery collision is active"),I(Current,"visible")==Expected&&I(Current,"contacts")==Expected&&B(R->Stations->AuditStellarContext(),"passed"));
        FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(Outer429Pad),false,Pilot);
        Check(FString(Site)+TEXT(" original cargo and boarding pad remains solid"),W->LineTraceSingleByChannel(Hit,FVector(1200,4000,50),FVector(1200,4000,-300),ECC_Visibility,Query)&&Hit.GetActor()==R->Stations&&Hit.ImpactPoint.Z>=-185&&Hit.ImpactPoint.Z<=-165);
        Visits.Add(V(Make({{"site",FString(Site)},{"art",Current},{"state",Clone(S0.Data())}})).Data);
    }
    Check(TEXT("normal independent campaign persists for separate-process reopen"),G.PrepareExit());
    FFileHelper::SaveStringToFile(Json(S0.Data()),*ExpectedPath,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    Set(Stats,"visits",Visits);Set(Stats,"finalState",Clone(S0.Data()));
    return Finish();
