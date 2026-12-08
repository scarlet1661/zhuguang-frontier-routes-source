bool AWayfarerWorld::ConfigureMineWorksite563()
{
    if(MineWorksite563Ready)return true;
    if(OuterArt.IsEmpty())return true;
    struct FSwap{UStaticMeshComponent* Original;UStaticMesh* Visual;FString Id;};TArray<FSwap> Swaps;
    for(int Number:{0,1,2,3,4,10,11,12}){
        const FString Id=FString::Printf(TEXT("belt_mine/%03d"),Number);UStaticMeshComponent* Original=nullptr;
        for(auto C:OuterArt)if(C&&C->ComponentTags.Contains(FName(*Id)))Original=C;
        if(!Original||!Original->GetStaticMesh())return false;
        auto Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Finish563/Meshes/")+Original->GetStaticMesh()->GetName()));
        if(!Mesh||Mesh->GetNumLODs()!=1||!Mesh->GetBoundingBox().Equals(Original->GetStaticMesh()->GetBoundingBox(),.03))return false;
        Swaps.Add({Original,Mesh,Id});
    }
    // Keep the original equipment and rock query meshes in place.
    // Only the private visible layer changes.
    for(const auto& P:Swaps){
        auto C=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(C);C->SetupAttachment(P.Original->GetAttachParent());
        C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(P.Visual);C->SetRelativeTransform(P.Original->GetRelativeTransform());
        C->SetForcedLodModel(1);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->SetCanEverAffectNavigation(false);
        C->SetCastShadow(P.Original->CastShadow);C->ComponentTags.Add(TEXT("MineWorksite563"));C->ComponentTags.Add(FName(*(P.Id+TEXT("/finish563"))));
        C->SetVisibility(false);C->SetHiddenInGame(true);C->RegisterComponent();
        for(auto& Old:StellarComponents)if(Old.Component.Get()==P.Original){Old.Visible=false;Old.Hidden=true;}
        FContextComponent Record;Record.Component=C;Record.Port=TEXT("belt_mine");Record.Visible=true;Record.Hidden=false;
        Record.Collision=ECollisionEnabled::NoCollision;StellarComponents.Add(Record);
    }
    MineWorksite563Ready=true;const auto Id=ActiveContext;const bool Enabled=ContextsEnabled;
    ActiveContext=TEXT("__mine_finish563__");return SetStellarContext(Id,Enabled);
}
