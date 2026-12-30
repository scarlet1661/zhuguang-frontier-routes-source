    // Test-only cut. No camera or pawn overrides. Visibility control never ships.
    if(Op==TEXT("state")&&Arg==TEXT("kit431")&&G.Started&&Runtime->Cabin&&
        !G.Seated&&!G.External&&!G.Flight.State.Dock.IsEmpty()){
        auto Detail431=Make({{"emergency",G.EmergencyLighting()},{"locked",G.EmergencyLocked()}});
        const int32 Mask431=I(In,"mask");
        AActor* Room431=Runtime->Cabin;
        TInlineComponentArray<UProceduralMeshComponent*> Cast431(Room431);
        int32 Seen431=0,Total431=0,Shown431=0;
        for(auto* C431:Cast431){
            const int32 Bit431=C431->ComponentHasTag(TEXT("K01.Kit431.Lead"))?1:
                C431->ComponentHasTag(TEXT("K01.Kit431.Spare"))?2:
                C431->ComponentHasTag(TEXT("K01.Kit431.Drink"))?4:0;
            if(!Bit431)continue;
            if(I(In,"apply")==1&&Mask431>=0&&Mask431<=7){
                C431->SetVisibility((Mask431&Bit431)!=0);
                C431->SetHiddenInGame((Mask431&Bit431)==0,false);
            }
            ++Total431;Seen431|=Bit431;
            if(C431->IsVisible()&&!C431->bHiddenInGame)Shown431|=Bit431;
            int32 Faces431=0,Skins431=0;
            for(int32 J431=0;J431<C431->GetNumSections();++J431){
                if(C431->GetMaterial(J431))++Skins431;
                if(auto* S431=C431->GetProcMeshSection(J431))Faces431+=S431->ProcIndexBuffer.Num()/3;
            }
            Detail431->SetObjectField(FString::FromInt(Bit431),Make({{"faces",Faces431},{"materials",Skins431},
                {"sections",C431->GetNumSections()},{"passable",C431->GetCollisionEnabled()==ECollisionEnabled::NoCollision}}));
        }
        Detail431->SetNumberField(TEXT("present"),Seen431);
        Detail431->SetNumberField(TEXT("count"),Total431);
        Detail431->SetNumberField(TEXT("visible"),Shown431);
        FVector Location431;FRotator Look431;
        PC->GetPlayerViewPoint(Location431,Look431);
        Detail431->SetArrayField(TEXT("eye"),Vector3(Location431));
        Detail431->SetArrayField(TEXT("ray"),Vector3(Look431.Vector()));
        Detail431->SetNumberField(TEXT("fov"),PC->PlayerCameraManager?PC->PlayerCameraManager->GetFOVAngle():0.f);
        Detail431->SetBoolField(TEXT("actualPawn"),PC->GetViewTarget()==Pawn);
        Packet->SetObjectField(TEXT("kit431"),Detail431);
    }
