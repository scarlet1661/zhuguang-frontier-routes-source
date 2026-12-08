// Private K-01 body set for the isolated playable. Uses the existing six-part
// presentation resolution and runs when the ship is created, in normal play.
    if (FPackageName::DoesPackageExist(TEXT("/Game/K01ShellMatch830/Meshes/part_02484"))) {
        UStaticMeshComponent* Hull = nullptr;
        TArray<TPair<UStaticMeshComponent*, UStaticMesh*>> Swaps;
        for (int32 I = 0; I < Parts().Num(); ++I) {
            const FString Id(Parts()[I].Id);
            if (Id != TEXT("part_02484") && Id != TEXT("part_02487") && Id != TEXT("part_02488")) continue;
            const FString Path = TEXT("/Game/K01ShellMatch830/Meshes/") + Id;
            UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Path);
            if (!Mesh) { UE_LOG(LogTemp, Error, TEXT("Missing private K01 shell %s"), *Path); return false; }
            Swaps.Emplace(Components[I], Mesh);
            if (Id == TEXT("part_02484")) Hull = Components[I];
        }
        UStaticMesh* Forward = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/K01ShellMatch830/Meshes/SM_K01_ForwardShell829"));
        if (!Hull || !Forward || Swaps.Num() != 3) return false;
        // Retain the four independent animated actors, their component transforms and rubber soles.
        for (const TCHAR* ShoeId : {TEXT("part_02190"),TEXT("part_02201"),TEXT("part_02218"),TEXT("part_02229")}) {
            UStaticMeshComponent* Foot=nullptr;
            for (TActorIterator<AActor> It(World); It; ++It) if (It->ActorHasTag(FName(ShoeId))) {
                if (Foot) return false;
                Foot=Cast<UStaticMeshComponent>(It->GetRootComponent());
            }
            UStaticMesh* Cap=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/K01ShellMatch830/Meshes/"))+ShoeId));
            if (!Foot || !Foot->GetStaticMesh() || Foot->GetCollisionEnabled()!=ECollisionEnabled::NoCollision || !Cap) return false;
            Swaps.Emplace(Foot,Cap);
        }
        UMaterialInterface* RevealFinish=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/K01ShellMatch830/Materials/MI_K01_DoorReturn"));
        TArray<UStaticMeshComponent*> DoorReturns;
        for (TActorIterator<AActor> It(World); It; ++It)
            if (It->ActorHasTag(TEXT("part_01126")) || It->ActorHasTag(TEXT("part_01128"))) {
                auto* Reveal=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if (!Reveal || Reveal->GetNumMaterials()!=1) return false;
                DoorReturns.Add(Reveal);
            }
        if (!RevealFinish || DoorReturns.Num()!=2) return false;
        TSet<FName> CoveredParts = { FName(TEXT("part_01872")), FName(TEXT("part_01901")),
            FName(TEXT("text_part_01871")), FName(TEXT("text_part_01900")),
            FName(TEXT("part_01138")), FName(TEXT("part_01139")),
            FName(TEXT("part_02473")), FName(TEXT("part_02474")), FName(TEXT("part_02477")) };
        for (int32 Id = 2491; Id <= 2506; ++Id) CoveredParts.Add(FName(*FString::Printf(TEXT("part_%05d"),Id)));
        TArray<UStaticMeshComponent*> OldShoulderDetails;
        for (TActorIterator<AActor> It(World); It; ++It) {
            for (const FName Tag : It->Tags) if (CoveredParts.Contains(Tag)) {
                auto* C = Cast<UStaticMeshComponent>(It->GetRootComponent());
                if (!C || C->GetCollisionEnabled() != ECollisionEnabled::NoCollision) {
                    UE_LOG(LogTemp,Error,TEXT("K01 private shoulder: unexpected component %s"),*Tag.ToString());
                    return false;
                }
                OldShoulderDetails.Add(C);
                break;
            }
        }
        if (OldShoulderDetails.Num() != CoveredParts.Num()) {
            UE_LOG(LogTemp,Error,TEXT("K01 private shoulder: found %d of %d old display components"),OldShoulderDetails.Num(),CoveredParts.Num());
            return false;
        }
        for (auto* C : OldShoulderDetails) C->SetStaticMesh(nullptr);
        for (auto* C : DoorReturns) C->SetMaterial(0,RevealFinish);
        for (const auto& Item : Swaps) {
            Item.Key->SetStaticMesh(Item.Value);
            Item.Key->EmptyOverrideMaterials();
        }
        AActor* Owner = Hull->GetOwner();
        auto* Trim = NewObject<UStaticMeshComponent>(Owner, TEXT("K01ForwardShell829"));
        Owner->AddInstanceComponent(Trim);
        Trim->SetMobility(EComponentMobility::Movable);
        Trim->SetupAttachment(Hull);
        // The additive FBX is in vessel coordinates; Hull_Main is pivot-local.
        Trim->SetRelativeLocation(FVector(366.4077997, -16.6405529, -138.2568359));
        Trim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Trim->SetGenerateOverlapEvents(false);
        Trim->SetCanEverAffectNavigation(false);
        Trim->SetStaticMesh(Forward);
        Trim->RegisterComponent();
    }
