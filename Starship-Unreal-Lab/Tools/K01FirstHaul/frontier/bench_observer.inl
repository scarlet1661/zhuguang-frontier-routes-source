    // Matched pairs use the very same ship, profile, lighting and target. Only
    // the reference component is swapped. A lowered survey camera is not a
    // player posture. Aim tests run through the real pawn after it is restored.
    if(Op==TEXT("state") && Arg==TEXT("bench304") && G.Started && Runtime->Cabin &&
       !G.Seated && !G.External && !G.Flight.State.Dock.IsEmpty()){
        AActor* Room304=Runtime->Cabin;
        UStaticMeshComponent* Old304=nullptr;
        UProceduralMeshComponent* New304=nullptr;
        int32 OldCount304=0,NewCount304=0,Tris304=0,Surfaces304=0;
        TInlineComponentArray<UStaticMeshComponent*> Fitted304(Room304);
        for(auto* C304:Fitted304)if(C304->GetStaticMesh()&&C304->GetStaticMesh()->GetFName()==TEXT("SM_BenchTask")){
            ++OldCount304;Old304=C304;
        }
        TInlineComponentArray<UProceduralMeshComponent*> Cast304(Room304);
        for(auto* C304:Cast304)if(C304->ComponentHasTag(TEXT("K01.Aft.Workstand"))){
            ++NewCount304;New304=C304;
        }
        auto Detail304=Make({{"stock",OldCount304},{"workstand",NewCount304},
                             {"emergency",G.EmergencyLighting()},{"locked",G.EmergencyLocked()}});
        if(New304&&Old304&&OldCount304==1&&NewCount304==1){
            for(int32 J304=0;J304<New304->GetNumSections();++J304){
                if(New304->GetMaterial(J304))++Surfaces304;
                if(auto* S304=New304->GetProcMeshSection(J304))Tris304+=S304->ProcIndexBuffer.Num()/3;
            }
            const int32 Pick304=I(In,"comparison");
            if(Pick304==1||Pick304==2){
                Old304->SetVisibility(Pick304==1);
                Old304->SetHiddenInGame(Pick304==2,false);
                New304->SetVisibility(Pick304==2);
                New304->SetHiddenInGame(Pick304==1,false);
            }
            Detail304->SetNumberField(TEXT("triangles"),Tris304);
            Detail304->SetNumberField(TEXT("materials"),Surfaces304);
            Detail304->SetBoolField(TEXT("aligned"),New304->GetAttachParent()==Old304->GetAttachParent()&&
                   New304->GetComponentTransform().Equals(Old304->GetComponentTransform(),.001));
            Detail304->SetBoolField(TEXT("plain"),Old304->IsVisible()&&!Old304->bHiddenInGame);
            Detail304->SetBoolField(TEXT("fitted"),New304->IsVisible()&&!New304->bHiddenInGame);
            Detail304->SetBoolField(TEXT("passable"),New304->GetCollisionEnabled()==ECollisionEnabled::NoCollision);
        }
        const int32 View304=I(In,"sight");
        if(View304==4)PC->SetViewTarget(Pawn);
        else if(View304>=1&&View304<=3){
            const FVector Survey304[]={FVector(-756.9,2.4,166.1),FVector(-846,118,166.1),FVector(-790,30,100)};
            const FRotator Face304[]={FRotator(-12,180,0),FRotator(-24,229,0),FRotator(-13,184,0)};
            auto* Eye304=Runtime->GetWorld()->SpawnActor<ACameraActor>(Survey304[View304-1],Face304[View304-1]);
            if(Eye304){
                Eye304->GetCameraComponent()->SetFieldOfView(76.f);
                Eye304->GetCameraComponent()->SetConstraintAspectRatio(false);
                PC->SetViewTarget(Eye304);
            }
        }
        FVector Location304;FRotator Look304;
        PC->GetPlayerViewPoint(Location304,Look304);
        Detail304->SetArrayField(TEXT("eye"),Vector3(Location304));
        Detail304->SetArrayField(TEXT("ray"),Vector3(Look304.Vector()));
        Detail304->SetNumberField(TEXT("fov"),PC->PlayerCameraManager?PC->PlayerCameraManager->GetFOVAngle():0.f);
        Detail304->SetBoolField(TEXT("actualPawn"),PC->GetViewTarget()==Pawn);
        Packet->SetObjectField(TEXT("bench304"),Detail304);
    }
