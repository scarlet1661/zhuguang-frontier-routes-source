// Keep the current terrain visible while the new draw state is prepared.
struct FStagedMineSurface
{
    TArray<UStaticMeshComponent*> Pending;
    int WaitFrames=0;
    bool Committed=false;
    bool TryCommit(AWayfarerGameRuntime& R,APlayerController& PC,FMineRuntime283& Mine,
        const TMap<FString,UMaterialInterface*>& Variants)
    {
        if(Committed)return true;
        if(Pending.IsEmpty()){
            for(auto Old:Mine.Pieces){
                auto C=NewObject<UStaticMeshComponent>(R.Stations);
                R.Stations->AddInstanceComponent(C);
                C->SetMobility(EComponentMobility::Movable);
                C->SetupAttachment(Mine.Root);
                C->SetRelativeTransform(Old->GetRelativeTransform());
                C->SetStaticMesh(Old->GetStaticMesh());
                C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                C->SetGenerateOverlapEvents(false);C->SetCanEverAffectNavigation(false);
                C->SetForcedLodModel(Old->GetForcedLodModel());
                for(int i=0;i<Old->GetNumMaterials();++i){
                    const auto Name=Old->GetStaticMesh()->GetMaterial(i)->GetName();
                    if(Name==TEXT("MI_AGP005B_VPond"))C->SetMaterial(i,Variants.FindChecked(TEXT("VPond_R50")));
                    else if(auto MI=Variants.Find(Name+TEXT("_Local")))C->SetMaterial(i,*MI);
                }
                PC.HiddenPrimitiveComponents.Add(C);
                C->RegisterComponent();
                Pending.Add(C);
            }
        }
        ++WaitFrames;
        if(WaitFrames<2)return false;
        for(auto C:Pending)if(C->IsPSOPrecaching()||!C->GetSceneProxy())return false;
        for(auto C:Pending)PC.HiddenPrimitiveComponents.Remove(C);
        for(auto Old:Mine.Pieces)Old->DestroyComponent();
        Mine.Pieces=MoveTemp(Pending);
        Committed=true;
        return true;
    }
};
