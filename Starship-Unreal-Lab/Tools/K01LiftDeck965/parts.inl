            if(StowMovie && Step>0){
                Map Tracked=Make({});
                for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                    for(const TCHAR* Tag:{TEXT("part_00494"),TEXT("part_00534"),TEXT("part_00540"),
                        TEXT("part_00409"),TEXT("part_00695"),TEXT("part_00710")}){
                        if(!It->ActorHasTag(Tag))continue;
                        auto* SM=Cast<UStaticMeshComponent>(It->GetRootComponent());
                        if(!SM || !SM->GetStaticMesh())continue;
                        const auto Xf=SM->GetComponentTransform().GetRelativeTransform(Ship);
                        Tracked->SetObjectField(Tag,Make({{"asset",SM->GetStaticMesh()->GetPathName()},
                            {"visible",SM->IsVisible()&&!It->IsHidden()},{"x",Xf.GetLocation().X},
                            {"y",Xf.GetLocation().Y},{"z",Xf.GetLocation().Z},{"roll",Xf.Rotator().Roll}}));
                    }
                }
                if(!Need(Tracked->Values.Num()==6,TEXT("deck, both mounts, stair and both cover skins tracked")))return Result(false);
                Metrics.Add(V(Make({{"stowFrame",Step-1},{"tracked",Tracked}})).Data);
            }
