    // The step stringers and lap hinges share the 954 origins. Keep the
    // deck's existing contact proxies and the finish already bound on board.
    {
        auto* Flight=Resolve(TEXT("n00319"));
        if(!Flight || Flight!=Nodes.FindRef(TEXT("part_00292")))return false;
        auto StairPiece=[](const FString& S){
            const FString Asset=TEXT("SM_Stair_")+S;
            return LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/FirstHaulAccess/")+Asset+TEXT(".")+Asset));
        };
        UMaterialInterface* PostMetal=nullptr;
        UMaterialInterface* StringerFinish=nullptr;
        for(const TCHAR* PartId:{TEXT("part_00328"),TEXT("part_00348"),TEXT("part_00449"),TEXT("part_00452")})
        {
            auto* Piece=Actors.FindRef(PartId);
            auto* Visible=Piece?Piece->FindComponentByClass<UStaticMeshComponent>():nullptr;
            auto* Section=StairPiece(PartId);
            if(!Visible||!Section||!Visible->GetMaterial(0))return false;
            auto* Existing=Visible->GetMaterial(0);
            if(FString(PartId)==TEXT("part_00328"))StringerFinish=Existing;
            if(FString(PartId)==TEXT("part_00449"))PostMetal=Existing;
            if(!Visible->SetStaticMesh(Section))return false;
            Visible->SetMaterial(0,Existing);
        }
        for(const TCHAR* SideKey:{TEXT("A31_L_Rail"),TEXT("A31_R_Rail")})
        {
            for(const TCHAR* Kind:{TEXT("Boss0"),TEXT("Boss1"),TEXT("Upright0"),TEXT("Upright1"),TEXT("Grip")})
            {
                const FString NameKey=FString(SideKey)+Kind;
                auto* Section=StairPiece(NameKey);
                if(!Section || Nodes.Contains(NameKey))return false;
                auto* Piece=NewObject<UStaticMeshComponent>(this,FName(*NameKey));
                AddInstanceComponent(Piece);
                Piece->SetMobility(EComponentMobility::Movable);
                Piece->SetupAttachment(Flight);
                Piece->SetStaticMesh(Section);
                Piece->SetMaterial(0,NameKey.Contains(TEXT("Boss"))?StringerFinish:PostMetal);
                Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Piece->SetCanEverAffectNavigation(false);
                if(NameKey.Contains(TEXT("Upright")))
                    Piece->SetRelativeLocation(FVector(NameKey.EndsWith(TEXT("1"))?128.:90.,0.,2.5));
                Piece->RegisterComponent();
                Nodes.Add(NameKey,Piece);
            }
        }
    }
