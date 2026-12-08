    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("actual game map loads"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerGameRuntime>(*I))R=P;}
    if(!Check(TEXT("actual map runtime"),R!=nullptr))return Finish();
    R->FixtureDirectory=FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_FIXTURE"));
    if(!Check(TEXT("load exact independent checkpoint through SaveStore"),R->Initialize([](int Lo,int){return Lo==0?99:18;}))){Set(Stats,"error",R->StartupError);return Finish();}
    ON_SCOPE_EXIT{R->Game.Reset();R->Save.Reset();};
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_CONFIRM"))==TEXT("1")){
        auto Expected=Parse(FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_EXPECTED")));
        const auto Before=Json(R->Game->Session.Data());
        Check(TEXT("second process restores exact terminal campaign and berth"),Expected&&Equal(V(Expected).Data,V(R->Game->Session.Data()).Data)&&R->Game->Flight.State.Dock==TEXT("haven"));
        R->Game->Resume();R->Execute(TEXT("act:deliver"));
        Check(TEXT("reopened completed freight cannot pay twice"),Before==Json(R->Game->Session.Data()));
        Set(Stats,"finalState",Clone(R->Game->Session.Data()));return Finish();
    }
    auto P=W->SpawnActor<AWayfarerCharacter>();P->SetActorTickEnabled(false);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(P);R->AttachPlayer(P);
    ON_SCOPE_EXIT{P->Runtime=nullptr;};
    R->Game->StellarEnabled=true;R->Game->Session.SmoothFlightCandidate=true;
    R->Game->Resume();P->SetExternal(true);R->Game->SetPresentationView(true,false);R->Game->Feet=FVector3f(1.3,.08,1.4);
    if(!Check(TEXT("same planetary candidate enabled in actual world"),R->Stations->EnablePlanetSurfaceCandidate()))return Finish();
    Check(TEXT("resume only the encountered unfinished route"),WFSecurity::Phase(R->Game->Session.Data())==TEXT("decision")&&R->Game->Session.Stage()==TEXT("rendezvous"));
    R->Execute(TEXT("encounter:escape"));
    if(!Check(TEXT("normal encounter command starts escape"),WFSecurity::Phase(R->Game->Session.Data())==TEXT("escape")))return Finish();
    int Steps=0,EncounterChoices=1,Resumes=0;bool LunarGround=false;List Trips;
    auto Step=[&](){
        R->Simulate(.1f);++Steps;
        const auto Phase=WFSecurity::Phase(R->Game->Session.Data());
        if(Phase==TEXT("decision")){R->Execute(TEXT("encounter:escape"));++EncounterChoices;}
        if(Phase==TEXT("await")){R->Execute(TEXT("travel"));++Resumes;}
        if(auto T=R->Stations->PlanetSurfaceCandidate()){auto D=T->Inspect();LunarGround|=S(D,"body")==TEXT("mining_moon")&&B(D,"visible")&&B(D,"walkCollisionReady");}
    };
    auto Drain=[&](){for(int J=0;J<3000&&R->Game->Cargo.Busy()&&!R->Game->Flight.SaveFailed;++J)Step();return !R->Game->Cargo.Busy();};
    auto Arrive=[&](const FString& Destination){
        for(int J=0;J<6000&&R->Game->Flight.State.Dock.IsEmpty()&&!R->Game->Flight.SaveFailed;++J)Step();
        const bool OK=R->Game->Flight.State.Dock==Destination;
        Trips.Add(V(Make({{"target",Destination},{"dock",R->Game->Flight.State.Dock},{"notice",R->Game->Message},{"passed",OK}})).Data);
        if(!OK)Set(Stats,"failureState",Clone(R->Game->Session.Data()));return OK;
    };
    if(!Check(TEXT("post-encounter route reaches real lunar landing"),Arrive(TEXT("mine_surface")))){Set(Stats,"trips",Trips);return Finish();}
    Check(TEXT("lunar near surface has live physical geometry"),LunarGround);
    R->Execute(TEXT("act:deliver"));
    if(!Check(TEXT("food delivered and actual rover queue completes"),Drain()&&R->Game->Session.Stage()==TEXT("settled")))return Finish();
    const auto Credit=I(R->Game->Session.Data(),"credits");R->Execute(TEXT("act:deliver"));
    Check(TEXT("lunar settlement occurs once"),Credit==I(R->Game->Session.Data(),"credits"));
    R->Execute(TEXT("act:next"));R->Execute(TEXT("order:mine_ore"));R->Execute(TEXT("act:accept"));R->Execute(TEXT("act:load"));
    if(!Check(TEXT("lunar ore loads through original mechanisms"),Drain()&&R->Game->Session.Stage()==TEXT("rendezvous")))return Finish();
    R->Execute(TEXT("travel"));
    if(!Check(TEXT("lunar departure returns to orbital haven"),Arrive(TEXT("haven")))){Set(Stats,"trips",Trips);return Finish();}
    R->Execute(TEXT("act:deliver"));
    Check(TEXT("ore unloads and settles"),Drain()&&R->Game->Session.Stage()==TEXT("settled"));
    Check(TEXT("final ordinary checkpoint persists for separate process"),R->Game->PrepareExit());
    Set(Stats,"finalState",Clone(R->Game->Session.Data()));Set(Stats,"steps",Steps);Set(Stats,"encounterChoices",EncounterChoices);Set(Stats,"resumes",Resumes);Set(Stats,"trips",Trips);
    return Finish();
