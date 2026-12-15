    // The landing house is rigid. Its five inactive slips retain exactly
    // the same shut machinery as the openable room; no loose proxy props.
    Metal Locks;
    if(!Stock){
        GrainLock Bed(Locks);Bed.block(false);Bed.block(true);
    }
    UMaterialInterface* Quay[Count]={
        metalFinish({.016f,.025f,.033f},.54f,.29f),
        metalFinish({.091f,.102f,.101f},.56f,.47f),
        metalFinish({.255f,.314f,.241f},.47f,.35f),
        Paint[Porcelain],Paint[Edge],metalFinish({.613f,.383f,.117f},.46f,.37f),
        metalFinish({.04f,.109f,.126f},.23f,.42f,{.006f,.029f,.032f}),
        facing(Owner,{.239f,.296f,.255f},{.129f,.192f,.198f},.48f,.18f),
        facing(Owner,{.49f,.43f,.31f},{.277f,.254f,.176f},.48f,.14f)
    };
    for(auto* q:Quay)if(!q)return nullptr;
    auto* Apron=Locks.mount(Owner,Base,Base,Quay,TEXT("SeedQuay"),Stock?&Stock->Track:nullptr);
    Apron->SetRelativeLocation(AWayfarerWorld::Port(TEXT("meadow")));
    Apron->SetHiddenInGame(true);Apron->SetVisibility(false);
    Parts.Add(Apron);
    const FName Slots[Count]={TEXT("Seal"),TEXT("HardSteel"),TEXT("Primer"),TEXT("Porcelain"),
        TEXT("Edge"),TEXT("Mark"),TEXT("Glass"),TEXT("Lamp"),TEXT("Frost")};
    // Keep uncharted reserve castings independent from the fourth
    // (return radiance) channel as if they were sunlit station plates.
    UMaterialInterface* Shut[Count]={
        facing(Owner,{.0145f,.019f,.024f},{0,0,0},.74f,.14f),
        facing(Owner,{.068f,.084f,.087f},{0,0,0},.53f,.49f),
        facing(Owner,{.127f,.174f,.132f},{0,0,0},.61f,.16f),
        facing(Owner,{.232f,.246f,.217f},{0,0,0},.56f,.21f),
        facing(Owner,{.186f,.21f,.19f},{0,0,0},.45f,.59f),
        facing(Owner,{.27f,.256f,.108f},{0,0,0},.52f,.31f),
        facing(Owner,{.028f,.071f,.077f},{.001f,.004f,.005f},.26f,.37f),
        nullptr,nullptr
    };
    for(int j=0;j<=Glass;++j)if(!Shut[j])return nullptr;
    for(const TCHAR* Item:{TEXT("Baffle"),TEXT("Left"),TEXT("Right")}){
        const auto MeshId=FString::Printf(TEXT("/Game/FirstHaulLocks/SM_%s.SM_%s"),Item,Item);
        auto* Mold=LoadObject<UStaticMesh>(nullptr,*MeshId);
        if(!Mold||Mold->GetStaticMaterials().IsEmpty())return nullptr;
        TArray<UMaterialInterface*> Palette;
        for(const auto& Slot:Mold->GetStaticMaterials()){
            int j=0;
            while(j<Count&&Slot.MaterialSlotName!=Slots[j])++j;
            if(j==Count)return nullptr;
            Palette.Add(Shut[j==Lamp||j==Frost?Glass:j]);
        }
        for(int end=0;end<2;++end){
            const FQuat Turn=end?FQuat(V3::ZAxisVector,UE_DOUBLE_PI):FQuat::Identity;
            const V3 Zero=AWayfarerWorld::Port(TEXT("meadow"))-V3(42000.*end,0.,0.);
            for(int bay=-1;bay<=1;++bay){
                if(!end&&!bay)continue;
                auto* Casting=NewObject<UStaticMeshComponent>(&Owner);
                Owner.AddInstanceComponent(Casting);
                Casting->SetupAttachment(Base);Casting->SetMobility(EComponentMobility::Movable);
                Casting->SetStaticMesh(Mold);
                Casting->SetGenerateOverlapEvents(false);Casting->SetCanEverAffectNavigation(false);
                Casting->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Casting->SetCastShadow(true);
                Casting->SetRelativeLocationAndRotation(Zero+Turn.RotateVector(Daybreak::socket(bay)*100.),Turn);
                Casting->SetVisibility(false);Casting->SetHiddenInGame(true);
                for(int j=0;j<Palette.Num();++j)Casting->SetMaterial(j,Palette[j]);
                Casting->ComponentTags.Add(TEXT("ReserveLock"));
                Casting->RegisterComponent();Parts.Add(Casting);
            }
        }
    }
