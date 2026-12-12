        // Do not apply the pocket conversion to earlier or unrelated compartments.
        const bool bInsetLeaves=Plan->HasField(TEXT("insetLeaves81")) && Plan->GetBoolField(TEXT("insetLeaves81"));
        TArray<TPair<USceneComponent*,FVector>> Skins;
        TMap<FString,UMaterialInterface*> OriginalFinishes;
        if(bInsetLeaves){
            const FVector Inward=AnchorFrame->GetComponentTransform().TransformVector(FVector(0.,-6.45,0.));
            for(int32 Id:{1095,1096,1097,1098,1099,1100,1106,1107,1108,1109,1110,1111}){
                const FString Tag=FString::Printf(TEXT("part_%05d"),Id);
                AActor* Actor=Actors.FindRef(Tag);
                USceneComponent* Face=Actor?Actor->GetRootComponent():nullptr;
                if(!Face || !Face->GetAttachParent() || Face->Mobility!=EComponentMobility::Movable){
                    Status.MissingAssets.Add(Tag+TEXT(":outer_skin"));
                    continue;
                }
                Skins.Emplace(Face,Face->GetComponentLocation()+Inward);
            }
            auto MatchFinish=[&](const TCHAR* Target,const TCHAR* From,int32 Slot){
                const auto* Stock=Actors.FindRef(From);
                UStaticMeshComponent* Render=Stock?Stock->FindComponentByClass<UStaticMeshComponent>():nullptr;
                UMaterialInterface* Surface=Render?Render->GetMaterial(Slot):nullptr;
                if(Surface)OriginalFinishes.Add(Target,Surface);
                else Status.MissingAssets.Add(FString(From)+TEXT(":missing_finish"));
            };
            MatchFinish(TEXT("BoardingFrame81"),TEXT("part_01117"),0);
            MatchFinish(TEXT("NativeFold811"),TEXT("part_01117"),1);
            MatchFinish(TEXT("NativeFold812"),TEXT("part_01117"),2);
            MatchFinish(TEXT("Pressure81"),TEXT("part_02239"),0);
            for(auto& Finish:OriginalFinishes){
                bool bOneSlot=false;
                for(int32 I=0;I<Modules.Num();++I)if(S(Modules[I]->AsObject(),"name")==Finish.Key){
                    bOneSlot=Meshes[I] && Meshes[I]->GetStaticMaterials().Num()==1;
                    break;
                }
                if(!bOneSlot)Status.MissingAssets.Add(Finish.Key+TEXT(":original_slot"));
            }
        }
