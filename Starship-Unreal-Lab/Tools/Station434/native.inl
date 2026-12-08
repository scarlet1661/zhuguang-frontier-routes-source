    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W0=Instance->GetWorld()){W0->BeginTearingDown();W0->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W0->DestroyWorld(false);GEngine->DestroyWorldContext(W0);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("ordinary complete game map loads"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I0(W);I0;++I0){I0->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerGameRuntime>(*I0))R=P;}
    if(!Check(TEXT("map runtime exists"),R!=nullptr))return Finish();
    const bool Reopen=FPlatformMisc::GetEnvironmentVariable(TEXT("WF434_MODE"))==TEXT("reopen");
    R->FixtureDirectory=Root+(Reopen?TEXT("_station_reopen"):TEXT("_station"));
    ON_SCOPE_EXIT{R->Game.Reset();R->Save.Reset();};
    if(!Reopen){
        auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF434_SEED"))));
        // Reuse earned credits and their complete verified ledger, unchanged.
        Set(Stats,"fixtureOpeningCredits",I(Seed,"credits"));
        auto Store=FWayfarerSaveStore::Fixture(R->FixtureDirectory);Store->Load();
        if(!Check(TEXT("independent campaign seed is valid and durable"),FWayfarerSession::Valid(Seed)&&Store->Persist(Seed)))return Finish();
    }
    if(!Check(TEXT("station configured through actual runtime startup"),R->Initialize([](int Lo,int){return Lo==0?99:18;})))return Finish();
    auto& G=*R->Game;auto& S0=G.Session;G.StellarEnabled=true;S0.SmoothFlightCandidate=true;G.Resume();
    const auto Interior=R->Stations->AuditStationInterior();
    Check(TEXT("private station has all meshes lights and physical contacts"),B(Interior,"ready")&&I(Interior,"components")==62&&I(Interior,"contacts")== (S0.Dock()==TEXT("outer_hub")?34:0));
    auto Pilot=W->SpawnActor<AWayfarerCharacter>(AWayfarerMechanisms::Unity(1.3,.08,1.4)+FVector(0,0,92),FRotator::ZeroRotator);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(Pilot);Pilot->SetActorTickEnabled(false);R->AttachPlayer(Pilot);
    ON_SCOPE_EXIT{Pilot->Runtime=nullptr;};
    auto Move=Pilot->GetCharacterMovement();Move->bRunPhysicsWithNoController=true;
    auto SyncFeet=[&](){const auto P=Pilot->GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(P.Y,P.Z,P.X)*.01f;G.SetPresentationView(Pilot->External,Pilot->Seated);};
    auto Step=[&](float Dt){SyncFeet();R->Simulate(Dt);R->RefreshInput();++GFrameCounter;W->Tick(LEVELTICK_All,Dt);};
    if(Reopen){
        Check(TEXT("separate process restores exact station transaction state"),Json(S0.Data())==Json(Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF434_EXPECTED")))))&&S0.Dock()==TEXT("outer_hub"));
        SyncFeet();Check(TEXT("reopen uses ordinary ship safe point and never restores a stale counter"),G.StationService.IsEmpty()&&G.Aboard()&&Pilot->External&&I(R->Stations->AuditStationInterior(),"contacts")==34);
        Set(Stats,"restoredState",Clone(S0.Data()));return Finish();
    }
    auto Until=[&](TFunctionRef<bool()> Done){for(int J=0;J<32000&&!Done()&&!G.Flight.SaveFailed;++J){R->Simulate(.05f);const auto Phase=WFSecurity::Phase(S0.Data());if(Phase==TEXT("decision"))R->Execute(TEXT("encounter:escape"));if(Phase==TEXT("await"))R->Execute(TEXT("travel"));}return Done()&&!G.Flight.SaveFailed;};
    G.SetPresentationView(true,false);Pilot->SetExternal(true);SyncFeet();
    if(S0.Stage()==TEXT("settled"))if(!Check(TEXT("existing next-contract action preserves earned campaign funds"),G.Act(TEXT("next"))))return Finish();
    if(S0.Dock()!=TEXT("outer_hub"))if(!Check(TEXT("ordinary navigation reaches new station with original boarding machinery"),G.ChooseDestination(TEXT("outer_hub"))&&G.Travel()&&Until([&](){return S0.Dock()==TEXT("outer_hub")&&R->Ship->BoardingReady();})))return Finish();
    R->Simulate(.02f);
    FFileHelper::SaveStringToFile(Json(S0.Data()),*FPlatformMisc::GetEnvironmentVariable(TEXT("WF434_STATION_START")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    Check(TEXT("only local station contents are enabled"),I(R->Stations->AuditStationInterior(),"visible")==28&&I(R->Stations->AuditStationInterior(),"contacts")==34);
    Pilot->SetExternal(false);G.SetPresentationView(false,false);Pilot->SetInterfaceBlocked(false);Move->SetMovementMode(MOVE_Falling);
    List Walks;double WalkSeconds=0.;auto Vec=[](const FVector& P){return List{V(P.X).Data,V(P.Y).Data,V(P.Z).Data};};
    auto Walk=[&](const FString& Name,FVector Target,double MaxSeconds=12.){
        // A synthetic PlayerController has no local player. Use the engine's
        // existing controller-free physics path for internal movement inputs.
        if(Pilot->GetController())PC->UnPossess();
        const auto Start=Pilot->GetActorLocation();double Seconds=0.;bool Reached=false;FVector Last=Start;double Stuck=0.;
        for(int J=0;J<int(MaxSeconds/.02);++J){
            const auto At=Pilot->GetActorLocation();auto Delta=Target-At;Delta.Z=0;
            if(Delta.Size()<8){Reached=true;break;}
            Pilot->AddMovementInput(Delta.GetSafeNormal(),1,true);Step(.02f);Seconds+=.02;
            Stuck=FVector::DistSquared(Last,Pilot->GetActorLocation())<.04?Stuck+.02:0.;Last=Pilot->GetActorLocation();
            if(Pilot->GetActorLocation().Z< -600||Stuck>2.)break;
        }
        Move->StopMovementImmediately();WalkSeconds+=Seconds;
        auto Row=Make({{"leg",Name},{"start",Vec(Start)},{"end",Vec(Pilot->GetActorLocation())},{"target",Vec(Target)},{"seconds",Seconds},{"reached",Reached}});
        if(!Reached){
            FHitResult Hit;FCollisionQueryParams Q(SCENE_QUERY_STAT(Station434Walk),false,Pilot);auto Direction=(Target-Pilot->GetActorLocation()).GetSafeNormal2D();
            if(W->SweepSingleByChannel(Hit,Pilot->GetActorLocation(),Pilot->GetActorLocation()+Direction*100,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(32,89),Q)){
                Set(Row,"blocker",Hit.GetActor()?Hit.GetActor()->GetActorNameOrLabel():TEXT("none"));Set(Row,"component",Hit.GetComponent()?Hit.GetComponent()->GetName():TEXT("none"));Set(Row,"point",Vec(Hit.ImpactPoint));Set(Row,"normal",Vec(Hit.ImpactNormal));
            }
        }
        Walks.Add(V(Row).Data);Set(Stats,"walks",Walks);return Check(Name,Reached);
    };
    // One continuous walk; only the normal spawn is placed. No teleports between legs.
    if(!Walk(TEXT("ship corridor to boarding threshold"),FVector(0,130,0))||
       !Walk(TEXT("automatic doorway to deployed stair landing"),FVector(0,480,0))||
       !Walk(TEXT("down existing stairs onto station apron"),FVector(470,480,0))||
       !Walk(TEXT("clear stair foot"),FVector(900,480,0))||
       !Walk(TEXT("cross apron beside cargo route"),FVector(900,5800,0),22.)||
       !Walk(TEXT("turn into station connector"),FVector(0,5800,0))||
       !Walk(TEXT("connector airlock corridor and service hall"),FVector(0,10200,0),18.)||
       !Walk(TEXT("walk to trade counter"),FVector(-316,10770,0)))return Finish();
    Set(Stats,"outboundWalkSeconds",WalkSeconds);Check(TEXT("ordinary walk reaches useful hall within target travel time"),WalkSeconds>=15&&WalkSeconds<=35);
    auto Aim=[&](const FString& Id){if(!Pilot->GetController())PC->Possess(Pilot);FVector At,N0;if(!R->InteractionPoint(Id,At,N0))return false;PC->SetControlRotation((At-Pilot->Camera->GetComponentLocation()).Rotation());return R->InteractionTarget()==Id;};
    if(!Check(TEXT("counter requires actual aim reachable point and clear visibility"),Aim(TEXT("station_trade"))))return Finish();
    PC->SetControlRotation(PC->GetControlRotation()+FRotator(0,180,0));Check(TEXT("looking away never offers counter interaction"),R->InteractionTarget().IsEmpty());
    Aim(TEXT("station_trade"));R->Interact();
    Check(TEXT("E opens existing station services and freezes walking"),G.StationService==TEXT("station_trade")&&G.RemoteServices()&&Move->MovementMode==MOVE_None);
    const auto Before=Json(S0.Data());auto Quote=S0.Quote(TEXT("water"),1,true);const auto Disk=Read(R->Save->Path());Set(Stats,"counterQuote",Quote);
    Check(TEXT("browsing station prices does not mutate save or enqueue cargo"),B(Quote,"ok")&&Json(S0.Data())==Before&&Read(R->Save->Path())==Disk&&!G.Cargo.Busy());
    R->Save->ReadOnly=true;
    Check(TEXT("refused counter purchase retains money goods save and queue"),!G.Trade(Quote)&&Json(S0.Data())==Before&&Read(R->Save->Path())==Disk&&!G.Cargo.Busy());
    R->Save->ReadOnly=false;
    if(!Check(TEXT("retry commits existing trade once and dispatches ship cargo"),G.Trade(Quote)&&G.Cargo.Busy()&&I(S0.Data(),"credits")==I(Parse(Before),"credits")-I(Quote,"total")))return Finish();
    Check(TEXT("stale repeated quote and departure ashore are refused"),!G.Trade(Quote)&&!G.Travel());
    if(!Check(TEXT("ship completes actual loading while player uses station counter"),Until([&](){return !G.Cargo.Busy();})))return Finish();
    Check(TEXT("counter can select a local contract using existing service guard"),G.SelectOrder(TEXT("belt_supply")));
    R->Interact();Check(TEXT("E closes counter and returns movement"),G.StationService.IsEmpty()&&Move->MovementMode==MOVE_Walking);
    if(!Walk(TEXT("walk to supplies booth"),FVector(865,10500,0)))return Finish();
    if(!Check(TEXT("supplies booth is reachable through the same aiming rule"),Aim(TEXT("station_supply"))))return Finish();
    R->Interact();auto Kit=S0.RepairKitQuote();Check(TEXT("booth uses port repair kit quote without a new fee"),G.StationService==TEXT("station_supply")&&G.RemoteServices()&&B(Kit,"ok"));
    Check(TEXT("save while ashore persists only campaign and not station viewpoint"),G.PrepareExit());
    {auto Copy=FWayfarerSaveStore::Fixture(Root+TEXT("_station_reopen"));Copy->Load();
        IFileManager::Get().MakeDirectory(*FPaths::GetPath(Copy->Path()),true);
        Check(TEXT("ashore committed envelope copied to independent reopen fixture"),FFileHelper::SaveStringToFile(Read(R->Save->Path()),*Copy->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));}
    FFileHelper::SaveStringToFile(Json(S0.Data()),*FPlatformMisc::GetEnvironmentVariable(TEXT("WF434_EXPECTED")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    Set(Stats,"persistedAshore",Clone(S0.Data()));R->Interact();
    if(!Walk(TEXT("return across hall"),FVector(0,10200,0))||!Walk(TEXT("return through corridor and airlock"),FVector(0,5800,0),18.)||
       !Walk(TEXT("return apron side"),FVector(900,5800,0))||!Walk(TEXT("return to stairs"),FVector(900,480,0),22.)||
       !Walk(TEXT("align at stair foot"),FVector(430,480,0))||!Walk(TEXT("climb original boarding stairs"),FVector(0,480,0))||
       !Walk(TEXT("reboard through automatic door"),FVector(0,130,0)))return Finish();
    SyncFeet();Check(TEXT("returned player is aboard with walking height retained"),G.Aboard()&&G.Feet.Y>-.2&&G.Feet.Y<.2);
    Pilot->SetExternal(true);SyncFeet();
    Check(TEXT("original ship quick services still work after station visit"),G.RemoteServices()&&G.ChooseDestination(TEXT("haven")));
    Check(TEXT("departure becomes usable after returning aboard"),G.Travel());
    Check(TEXT("switching away disables every station contact"),R->Stations->SetStellarContext(TEXT("haven"),true)&&I(R->Stations->AuditStationInterior(),"visible")==0&&I(R->Stations->AuditStationInterior(),"contacts")==0);
    // Preserve the deliberate ashore-save checkpoint for separate-process reopen.
    Set(Stats,"station",Interior);Set(Stats,"walkingSpeedCmS",Move->MaxWalkSpeed);
    return Finish();
