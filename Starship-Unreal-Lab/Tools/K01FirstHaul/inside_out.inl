    Metal Engine;
    livedDeck(Engine,2);
    Engine.mount(Owner,Ship,Ship,Fin,TEXT("KestrelEngine"));
    Metal Bunk;
    livedQuarters(Bunk,false);
    UMaterialInterface* Cloth[Count];
    UMaterialInterface* Outside[Count];
    for(int32 i=0;i<Count;++i)Cloth[i]=Outside[i]=Fin[i];
    auto* Oat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayCanvas.M_WayCanvas"));
    auto* Duck=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WaySaddle.M_WaySaddle"));
    if(!Oat||!Duck){UE_LOG(LogTemp,Error,TEXT("K01 berth missing woven cloth"));return;}
    Cloth[Primer]=Oat;Cloth[Seal]=Duck;
    Bunk.mount(Owner,Ship,Ship,Cloth,TEXT("KestrelBunk"));
    Metal Drive;
    Outside[Frost]=Fin[Seal];
    propulsionShell(Drive);
    engineeringGallery(Drive);
    Drive.mount(Owner,Ship,Ship,Outside,TEXT("KestrelHull"));
