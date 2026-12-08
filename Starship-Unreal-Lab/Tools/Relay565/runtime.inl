bool AWayfarerWorld::ConfigureRelaySurfaces565()
{
    if(RelaySurfaces565Ready)return true;
    if(!RelayRestoredArray||!RelayDamagedArray)return false;
    struct FSwap{UStaticMeshComponent* Original;UStaticMesh* Visual;FString Id;};TArray<FSwap> Swaps;
    for(int Number:{0,1,2,3,4,5,6}){
        const FString Id=FString::Printf(TEXT("silent_relay/%03d"),Number);UStaticMeshComponent* Original=nullptr;
        for(auto C:OuterArt)if(C&&C->ComponentTags.Contains(FName(*Id)))Original=C;
        if(!Original||!Original->GetStaticMesh())return false;
        auto Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Finish565/Meshes/")+Original->GetStaticMesh()->GetName()));
        if(!Mesh||Mesh->GetNumLODs()!=1||!Mesh->GetBoundingBox().Equals(Original->GetStaticMesh()->GetBoundingBox(),.03))return false;
        Swaps.Add({Original,Mesh,Id});
    }
    auto Restored=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/World428/Finish565/Meshes/SM_W06_Relay_ArrayRestored"));
    if(!Restored||!Restored->GetBoundingBox().Equals(RelayRestoredArray->GetStaticMesh()->GetBoundingBox(),.03))return false;
    for(const auto& P:Swaps){
        auto C=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(C);C->SetupAttachment(P.Original->GetAttachParent());
        C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(P.Visual);C->SetRelativeTransform(P.Original->GetRelativeTransform());
        C->SetForcedLodModel(1);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->SetCanEverAffectNavigation(false);
        C->SetCastShadow(P.Original->CastShadow);C->ComponentTags.Add(TEXT("RelaySurfaces565"));C->ComponentTags.Add(FName(*(P.Id+TEXT("/finish565"))));
        C->SetVisibility(false);C->SetHiddenInGame(true);C->RegisterComponent();
        for(auto& Old:StellarComponents)if(Old.Component.Get()==P.Original){Old.Visible=false;Old.Hidden=true;}
        const bool Visible=P.Original!=RelayDamagedArray||!RelayOnline;
        FContextComponent Record;Record.Component=C;Record.Port=TEXT("silent_relay");Record.Visible=Visible;Record.Hidden=!Visible;
        Record.Collision=ECollisionEnabled::NoCollision;StellarComponents.Add(Record);
        if(P.Original==RelayDamagedArray)RelayDamagedSkin=C;
    }
    RelayRestoredArray->SetStaticMesh(Restored);RelayRestoredArray->ComponentTags.Add(TEXT("RelaySurfaces565"));
    RelayRestoredArray->ComponentTags.Add(TEXT("silent_relay/004/restored/finish565"));
    RelaySurfaces565Ready=true;const auto Id=ActiveContext;const bool Enabled=ContextsEnabled;
    ActiveContext=TEXT("__relay_finish565__");return SetStellarContext(Id,Enabled);
}
