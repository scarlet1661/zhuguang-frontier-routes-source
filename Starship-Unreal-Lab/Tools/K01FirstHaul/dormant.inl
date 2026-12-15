    // Survey-standard sectors. Each is a single shared local-coordinate hall.
    // The live sector above owns its ramps, signals and moving ships exclusively.
    UStaticMesh* Castings[4]={
        LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulLocks/SM_Annex.SM_Annex")),
        LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulLocks/SM_Baffle.SM_Baffle")),
        LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulLocks/SM_Left.SM_Left")),
        LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulLocks/SM_Right.SM_Right"))};
    const FName Swatches[Count]={TEXT("Seal"),TEXT("HardSteel"),TEXT("Primer"),TEXT("Porcelain"),TEXT("Edge"),
            TEXT("Mark"),TEXT("Glass"),TEXT("Lamp"),TEXT("Frost")};
    TArray<UMaterialInterface*> Colours[4];
    for(int i=0;i<4;++i){
        if(!Castings[i]||!Castings[i]->GetStaticMaterials().Num())return nullptr;
        for(const FStaticMaterial& Slot:Castings[i]->GetStaticMaterials()){
            int k=0;
            while(k<Count&&Slot.MaterialSlotName!=Swatches[k])++k;
            if(k==Count)return nullptr;
            Colours[i].Add(i==0?Paint[k]:i>=2&&k==Glass?SheetGlass:Doors[k]);
        }
    }
    for(int districtNo=1;districtNo<Daybreak::Districts;++districtNo){
        const auto basis=Port.district(districtNo);
        const auto rotation=FRotationMatrix::MakeFromXY(basis.n,basis.t).ToQuat();
        auto placeUnit=[&](int kind,V3 local){
            auto* Panel=NewObject<UStaticMeshComponent>(&Owner);
            Owner.AddInstanceComponent(Panel);
            Panel->SetupAttachment(Base);
            Panel->SetMobility(EComponentMobility::Movable);
            Panel->SetStaticMesh(Castings[kind]);
            Panel->SetCanEverAffectNavigation(false);Panel->SetGenerateOverlapEvents(false);
            Panel->SetCollisionEnabled(ECollisionEnabled::NoCollision);Panel->SetCastShadow(true);
            Panel->SetRelativeTransform(FTransform(rotation,Origin+basis.at(local)*100.));
            Panel->SetVisibility(false);Panel->SetHiddenInGame(true);
            for(int k=0;k<Colours[kind].Num();++k)Panel->SetMaterial(k,Colours[kind][k]);
            Panel->ComponentTags.Add(TEXT("ReserveLock"));
            Panel->RegisterComponent();Parts.Add(Panel);
        };
        placeUnit(0,V3::ZeroVector);
        for(int id=-1;id<=1;id++)for(int k=1;k<4;k++)placeUnit(k,Daybreak::socket(id));
    }
