        static int32 WideMillis=0,GateSamples=0,ReceivingBay=INDEX_NONE;
        static double InnerGap=1.e9,LeftGap=1.e9,RightGap=1.e9;
        static TArray<UPrimitiveComponent*> InnerGateParts;
        const bool WideReview=FCString::Strstr(FCommandLine::Get(),TEXT("wide-"))!=nullptr;
        if(WideReview){
            if(!FrozenTrip.IsSet()){
                auto Empty=Clone(Loaded);Set(Empty,"stage","available");Set(Empty,"loaded",0);
                auto E=M(Empty,"economy");Set(E,"ledger",List{});
                for(const auto& Good:WFEconomy::Goods(E)){
                    Set(M(E,"hold")->GetObjectField(Good),"units",0);
                    Set(M(E,"hold")->GetObjectField(Good),"cost",0);
                }
                auto Full=Clone(Empty);Set(M(M(M(Full,"economy"),"hold"),"ore"),"units",8);
                R.Cargo->Model.Finish(Empty);R.Cargo->Apply();R.Cargo->Enqueue(Empty,Full);
                ReceivingBay=R.Cargo->Model.Carrier.Index;
                if(!Need(R.Cargo->Model.BayMoving(ReceivingBay),TEXT("active order has a receiving berth")))return Result(false);
                FrozenTrip.Emplace(R.Cargo->Model);
                for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                    for(auto Tag:{TEXT("part_00547"),TEXT("part_00550"),TEXT("part_00553"),TEXT("part_00556"),
                                  TEXT("contact_0079"),TEXT("contact_0080"),TEXT("contact_0081"),TEXT("contact_0082"),
                                  TEXT("part_00560"),TEXT("part_00563"),TEXT("part_00566"),TEXT("part_00569"),TEXT("part_00572"),TEXT("part_00575")}){
                        if(It->ActorHasTag(Tag))if(auto* Prim=It->FindComponentByClass<UPrimitiveComponent>())InnerGateParts.Add(Prim);
                    }
                }
                if(!Need(InnerGateParts.Num()>=10,TEXT("inner gate metal and contact present")))return Result(false);
            }
            R.Cargo->Model=FrozenTrip.GetValue();R.Cargo->Apply();
            if(!Warm&&!Pending && RequestedFrame.StartsWith(TEXT("wide-"))){
                const int32 GoalMs=FCString::Atoi(*RequestedFrame.Mid(5));
                bool Gauged=false;FVector LastSize(0),LastPos(0);
                for(;WideMillis<GoalMs;WideMillis+=5){
                    R.Cargo->Advance(.005f,true);
                    if(!R.Cargo->Model.CarrierVisible || R.Cargo->Model.CarrierPosition.X>9.f ||
                       R.Cargo->Model.CarrierPosition.X<3.f)continue;
                    TInlineComponentArray<UBoxComponent*> Boxes(R.Cargo);
                    for(auto* Box:Boxes){
                        if(!Box->ComponentHasTag(TEXT("WideFreight964")) || Box->GetCollisionEnabled()==ECollisionEnabled::NoCollision)continue;
                        const FBox FreightBox=Box->CalcBounds(Box->GetComponentTransform().GetRelativeTransform(Ship)).GetBox();
                        LastSize=FreightBox.GetSize();LastPos=FreightBox.GetCenter();Gauged=true;
                        for(auto* GatePart:InnerGateParts){
                            const auto FrameBox=GatePart->CalcBounds(GatePart->GetComponentTransform().GetRelativeTransform(Ship)).GetBox();
                            const double YGap=FMath::Max(FreightBox.Min.Y-FrameBox.Max.Y,FrameBox.Min.Y-FreightBox.Max.Y);
                            if(YGap>=0)continue;
                            const double XGap=FMath::Max(FreightBox.Min.X-FrameBox.Max.X,FrameBox.Min.X-FreightBox.Max.X);
                            const double ZGap=FMath::Max(FreightBox.Min.Z-FrameBox.Max.Z,FrameBox.Min.Z-FreightBox.Max.Z);
                            InnerGap=FMath::Min(InnerGap,FMath::Max(XGap,ZGap));++GateSamples;
                            if(GatePart->GetOwner()->ActorHasTag(TEXT("contact_0081")))LeftGap=FMath::Min(LeftGap,XGap);
                            if(GatePart->GetOwner()->ActorHasTag(TEXT("contact_0082")))RightGap=FMath::Min(RightGap,XGap);
                        }
                    }
                }
                FrozenTrip.Emplace(R.Cargo->Model);
                Metrics.Add(V(Make({{"wideMs",WideMillis},{"sized",Gauged},{"sizeCm",LastSize.ToString()},
                    {"centerCm",LastPos.ToString()},{"gatePairs",GateSamples},{"minGateClearCm",InnerGap},
                    {"leftCm",LeftGap},{"rightCm",RightGap},{"bayIndex",ReceivingBay},{"bayUnits",R.Cargo->Model.BayUnitsOnBoard(ReceivingBay)},
                    {"busy",R.Cargo->Model.Busy()},{"carrier",R.Cargo->Model.CarrierVisible}})).Data);
                if(Gauged && !Need(FMath::Abs(LastSize.X-190.)<.02 && FMath::Abs(LastSize.Y-164.)<.02,
                    TEXT("full-platform freight actual bounds")))return Result(false);
                if(GoalMs>=23000 && !Need(!R.Cargo->Model.Busy() && !R.Cargo->Model.CarrierVisible &&
                    R.Cargo->Model.BayUnitsOnBoard(ReceivingBay)==8,TEXT("load deposited; empty carrier returned")))return Result(false);
                if(GoalMs>=7400 && !Need(GateSamples>0 && LeftGap>2 && RightGap>2 && InnerGap>0,
                    TEXT("wide freight clears both jambs, moving header and nested guides")))return Result(false);
            }
        }
