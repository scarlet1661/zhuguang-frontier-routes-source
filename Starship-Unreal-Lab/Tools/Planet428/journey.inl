    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("actual full game map loads"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))){Set(Stats,"error",Error);return Finish();}
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerGameRuntime>(*I))R=P;}
    if(!Check(TEXT("full map has runtime"),R!=nullptr))return Finish();
    R->FixtureDirectory=FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_FIXTURE"))+TEXT("_fullgame");
    if(!Check(TEXT("ordinary runtime startup with independent synthetic save"),R->Initialize([](int Lo,int){return Lo==0?99:18;}))){Set(Stats,"startupError",R->StartupError);return Finish();}
    auto P=W->SpawnActor<AWayfarerCharacter>();P->SetActorTickEnabled(false);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(P);R->AttachPlayer(P);
    if(!Check(TEXT("planet candidate admitted only in isolated full game"),R->Stations->EnablePlanetSurfaceCandidate()))return Finish();
    auto Journey=WFSmoothFlight::Audit(*R);Set(Stats,"journey",Journey);
    Check(TEXT("two planets and orbital return with actual map hull clearance, cargo, handoff and synthetic recovery"),B(Journey,"passed"));
    Check(TEXT("standalone game has no network driver"),W->GetNetDriver()==nullptr&&W->GetNetMode()==NM_Standalone);
    R->Game.Reset();R->Save.Reset();P->Runtime=nullptr;
    return Finish();
