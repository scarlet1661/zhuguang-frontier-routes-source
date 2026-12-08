        if (PrivateNozzles) {
            for (const TCHAR* Id : {TEXT("part_02475"), TEXT("part_02476")}) {
                UStaticMeshComponent* Ring = nullptr;
                for (TActorIterator<AActor> It(World); It; ++It) if (It->ActorHasTag(FName(Id))) {
                    if (Ring) return false;
                    Ring = Cast<UStaticMeshComponent>(It->GetRootComponent());
                }
                UStaticMesh* Next = LoadObject<UStaticMesh>(nullptr, *(FString(TEXT("/Game/K01Nozzle832/Meshes/")) + Id));
                if (!Next || !Ring || !Ring->GetStaticMesh() || Ring->GetCollisionEnabled() != ECollisionEnabled::NoCollision) return false;
                Swaps.Emplace(Ring, Next);
            }
        }
