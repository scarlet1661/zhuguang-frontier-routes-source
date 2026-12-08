TArray<UPrimitiveComponent*> Primitives;
                    R.Ship->GetComponents(Primitives);
                    auto** Found=Primitives.FindByPredicate([](UPrimitiveComponent* C){return C->GetFName()==TEXT("K01DockBridge");});
                    if(!Need(Found!=nullptr,TEXT("bridge present on deck")))return Result(false);
                    auto* Bridge=*Found;
                    const auto DeckOrigin=Ship.InverseTransformPosition(Deck.GetLocation());
                    const bool Open=Name==TEXT("ground.png")||Name==TEXT("load-park.png");
                    if(!Need((Bridge->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)==Open,TEXT("bridge contact follows terminal pose")))return Result(false);
                    const auto Tip=Ship.InverseTransformPosition(Bridge->GetComponentTransform().TransformPosition(FVector(0,56,0)));
                    if(Open){
                        FHitResult Heel,Toe;
                        auto At=[&](double Y,FHitResult& Hit){
                            const auto P=Bridge->GetComponentTransform().TransformPosition(FVector(0,Y,0));
                            return Bridge->LineTraceComponent(Hit,P+FVector::UpVector*8.,P-FVector::UpVector*8.,FCollisionQueryParams());
                        };
                        if(!Need(At(.2,Heel)&&At(55.9,Toe)&&FMath::Abs(Tip.Z+163.5)<.4,TEXT("hinged toe reaches dock with walkable contact")))return Result(false);
                    }else if(!Need(Deck.InverseTransformPosition(Ship.TransformPosition(Tip)).Y<81.,TEXT("bridge fully inside deck before lift")))return Result(false);
                    double WGap=0.,SkidRange=0.;
                    if(Name.StartsWith(TEXT("load-"))){
                        const auto Rover=R.Cargo->RoverPoseInShip();
                        for(double X:{-45.,45.})for(double Y:{-66.,66.}){
                            const auto P=Ship.TransformPosition(Rover.TransformPosition(FVector(X,Y,0)));
                            FHitResult Hit;
                            if(!Need(M->LineTraceComponent(Hit,P+FVector::UpVector*8.,P-FVector::UpVector*8.,FCollisionQueryParams()),TEXT("laden wheel over deck")))return Result(false);
                            WGap=FMath::Max(WGap,FMath::Abs(P.Z-Hit.ImpactPoint.Z));
                        }
                        for(double X:{-49.,0.,49.})for(double Y:{-58.,0.,58.}){
                            const auto P=Deck.TransformPosition(FVector(X,Y,1.)); FHitResult Hit;
                            if(!Need(M->LineTraceComponent(Hit,P+FVector::UpVector*5.,P-FVector::UpVector*5.,FCollisionQueryParams()),TEXT("skid bearing land on deck")))return Result(false);
                            SkidRange=FMath::Max(SkidRange,FMath::Abs(Hit.ImpactPoint.Z-P.Z));
                        }
                        if(!Need(WGap<.12&&SkidRange<.08,TEXT("four wheel contacts and all skid lands level")))return Result(false);
                    }
                    Metrics.Add(V(Make({{"frame",Name},{"deckTopZ",DeckOrigin.Z+1.},{"bridgeToeY",Tip.Y},
                        {"bridgeToeZ",Tip.Z},{"bridgeOpen",Open},{"wheelGapCm",WGap},{"skidLandErrorCm",SkidRange}})).Data);

