bool AWayfarerWorld::ConfigureNorthExterior561()
{
    if(NorthExterior561Ready)return true;
    if(!StationInteriorRoot||OuterArt.IsEmpty())return true;
    struct FSwap{UStaticMeshComponent* Original;UStaticMesh* Visual;FString Id;};TArray<FSwap> Swaps;
    for(int Number:{2,3,4,5,6,7,8,9,10,11}){
        const FString Id=FString::Printf(TEXT("outer_hub/%03d"),Number);UStaticMeshComponent* Original=nullptr;
        for(auto C:OuterArt)if(C&&C->ComponentTags.Contains(FName(*Id)))Original=C;
        if(!Original||!Original->GetStaticMesh())return false;
        auto Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Finish561/Meshes/")+Original->GetStaticMesh()->GetName()));
        if(!Mesh||Mesh->GetNumLODs()!=1||!Mesh->GetBoundingBox().Equals(Original->GetStaticMesh()->GetBoundingBox(),.03))return false;
        Swaps.Add({Original,Mesh,Id});
    }
    // Keep each original query mesh in place, including the installed window
    // opening. This private skin is applied only after the industrial clone.
    for(const auto& P:Swaps){
        auto C=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(C);C->SetupAttachment(P.Original->GetAttachParent());
        C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(P.Visual);C->SetRelativeTransform(P.Original->GetRelativeTransform());
        C->SetForcedLodModel(1);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->SetCanEverAffectNavigation(false);
        C->SetCastShadow(P.Original->CastShadow);C->ComponentTags.Add(TEXT("NorthExterior561"));C->ComponentTags.Add(FName(*(P.Id+TEXT("/finish561"))));
        C->SetVisibility(false);C->SetHiddenInGame(true);C->RegisterComponent();
        for(auto& Old:StellarComponents)if(Old.Component.Get()==P.Original){Old.Visible=false;Old.Hidden=true;}
        FContextComponent Record;Record.Component=C;Record.Port=TEXT("outer_hub");Record.Visible=true;Record.Hidden=false;
        Record.Collision=ECollisionEnabled::NoCollision;StellarComponents.Add(Record);
    }
    NorthExterior561Ready=true;const auto Id=ActiveContext;const bool Enabled=ContextsEnabled;
    ActiveContext=TEXT("__north_finish561__");return SetStellarContext(Id,Enabled);
}
