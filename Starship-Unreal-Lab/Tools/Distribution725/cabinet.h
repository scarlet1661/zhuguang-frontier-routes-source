inline bool SetDistributionCabinet(UWorld* World, bool bNew)
{
    const TCHAR* Stock=TEXT("/Game/Wayfarer/Inspection594/Workbay/Meshes/part_00253.part_00253");
    const TCHAR* Replacement=TEXT("/Game/Wayfarer/Distribution725/SM_K01_Distribution.SM_K01_Distribution");
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,bNew?Replacement:Stock);
    if (!Mesh) return false;
    const int32 Ids[]={253,254,255,256,257,258,259,260,261,1649,1650,1653,1654,1657,1658,1663,1664,1667,1668,1671,1672};
    TArray<UStaticMeshComponent*> Parts;
    for(int32 Id:Ids){
        const FName Tag(*FString::Printf(TEXT("part_%05d"),Id));
        UStaticMeshComponent* Component=nullptr;
        for(TActorIterator<AActor> It(World);It;++It){
            if(!It->ActorHasTag(Tag)) continue;
            if(Component) return false;
            Component=Cast<UStaticMeshComponent>(It->GetRootComponent());
        }
        if(!Component || Component->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) return false;
        Parts.Add(Component);
    }
    Parts[0]->SetStaticMesh(Mesh);
    for(int32 I=1;I<Parts.Num();++I) Parts[I]->SetHiddenInGame(bNew);
    return Parts[0]->GetStaticMesh()==Mesh;
}
