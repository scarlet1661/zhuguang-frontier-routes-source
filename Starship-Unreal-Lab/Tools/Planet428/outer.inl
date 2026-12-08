    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("actual game map loads"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerGameRuntime>(*I))R=P;}
    if(!Check(TEXT("actual map runtime"),R!=nullptr))return Finish();
    R->FixtureDirectory=FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_FIXTURE"))+TEXT("_outer");
    if(!Check(TEXT("synthetic runtime initializes original pad hull mechanisms"),R->Initialize([](int Lo,int){return Lo==0?99:18;})))return Finish();
    ON_SCOPE_EXIT{R->Game.Reset();R->Save.Reset();};
    auto Manifest=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_OUTER_MANIFEST"))));
    const auto Campaign=Json(R->Game->Session.Data());
    if(!Check(TEXT("author 105 instances bind to native frame in isolated complete game"),R->Stations->EnableOuterArtCandidate(Manifest)))return Finish();
    List Sites;
    for(const auto* Id:{TEXT("outer_hub"),TEXT("belt_mine"),TEXT("silent_relay")}){
        R->Stations->SetFlightPose(AWayfarerWorld::Port(Id),FQuat::Identity);R->Stations->SetStellarContext(Id,true);
        const auto Art=R->Stations->AuditOuterArt();int Expected=0;for(auto V0:A(Manifest,"pieces"))Expected+=S(V0->AsObject(),"site")==Id;
        Check(FString(Id)+TEXT(" only active site's meshes and collision admitted"),I(Art,"visible")==Expected&&I(Art,"contacts")==Expected&&B(R->Stations->AuditStellarContext(),"passed"));
        FWayfarerFlightSnapshot At;At.SceneContext=Id;At.Position=FWayfarerFlight::Port(Id);
        auto Front=At,Back=At,Above=At,Under=At;Front.Position.Z-=400;Back.Position.Z+=400;Above.Position.Y+=120;Under.Position.Y-=2;
        const bool Paths=R->Stations->SurfaceClearance(Front,At)&&R->Stations->SurfaceClearance(At,Back)&&R->Stations->SurfaceClearance(At,Above);
        Check(FString(Id)+TEXT(" full current hull fits both approaches and 120m vertical departure"),Paths);
        Check(FString(Id)+TEXT(" original deck still blocks downward flight"),!R->Stations->SurfaceClearance(At,Under));
        FCollisionQueryParams Q(SCENE_QUERY_STAT(Outer428),true);for(TActorIterator<AActor> I(W);I;++I)if(*I!=R->Stations)Q.AddIgnoredActor(*I);
        bool MeshContact=false;FString HitName;
        TArray<UStaticMeshComponent*> Components;R->Stations->GetComponents(Components);
        for(auto C:Components)if(C->ComponentTags.Contains(TEXT("OuterArt428"))&&C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision){
            const auto Box=C->Bounds.GetBox();FHitResult Hit;
            if(W->LineTraceSingleByChannel(Hit,Box.GetCenter()+FVector(0,0,Box.GetExtent().Z+50),Box.GetCenter()-FVector(0,0,Box.GetExtent().Z+50),ECC_Visibility,Q)&&Hit.GetComponent()&&Hit.GetComponent()->ComponentTags.Contains(TEXT("OuterArt428"))){MeshContact=true;HitName=Hit.GetComponent()->ComponentTags.Last().ToString();break;}
        }
        Check(FString(Id)+TEXT(" imported shell produces actual complex collision hit"),MeshContact);
        auto High=At;High.Position.Y+=200;
        Sites.Add(V(Make({{"id",FString(Id)},{"instances",Expected},{"normalRouteClear",Paths},{"solidHit",HitName},{"vertical200mClear",R->Stations->SurfaceClearance(At,High)}})).Data);
    }
    R->Stations->SetStellarContext(TEXT("agri_surface"),true);
    auto Gone=R->Stations->AuditOuterArt();Check(TEXT("switching back to original colony hides and disables all outer art"),I(Gone,"visible")==0&&I(Gone,"contacts")==0&&B(R->Stations->AuditStellarContext(),"passed"));
    Check(TEXT("art admission leaves independent campaign unchanged"),Campaign==Json(R->Game->Session.Data()));Set(Stats,"sites",Sites);
    return Finish();
