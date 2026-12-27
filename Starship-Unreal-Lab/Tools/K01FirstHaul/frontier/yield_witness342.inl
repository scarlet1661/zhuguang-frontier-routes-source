// A finite, observer-only experiment on throw-away copies of the active
// signed job. No coordinates or commands are accepted from the caller.
if(Op==TEXT("state")&&Arg==TEXT("halt342"))Packet->SetStringField(TEXT("halt342"),G.Cargo.Status());
if(Op==TEXT("state")&&Arg==TEXT("yield342")&&G.Cargo.Busy()){
    using FCart342=FWayfarerCargo;
    const auto Before342=Json(St);
    const auto Bill342=Clone(St);
    auto Walk342=G.Cargo;
    auto Log342=Make();
    const bool Off342=Walk342.TransferOutbound();
    const auto Stamp342=[](const FCart342& C342){
        return Make({{"remaining",C342.RemainingTransfers()},{"pending",C342.PendingUnits()},
                     {"tray",C342.Carrier.Index},{"u",C342.Carrier.Units},{"return",!C342.HasCarrier()},
                     {"truck",C342.OnTruckUnits()},{"received",C342.ReceivedThisBatch()},
                     {"in_store",C342.StoredOnRack()},{"latch",C342.ClampedMask()},
                     {"body",Array({double(C342.RoverPosition.X),double(C342.RoverPosition.Y),double(C342.RoverPosition.Z)})},
                     {"load",Array({double(C342.CarrierPosition.X),double(C342.CarrierPosition.Y),double(C342.CarrierPosition.Z)})},
                     {"fork",Array({double(C342.ToolTarget.X),double(C342.ToolTarget.Y),double(C342.ToolTarget.Z)})},
                     {"grip",double(C342.Retract)},{"deck",double(C342.LiftHeight)},{"door",double(C342.GateHeight)},
                     {"slots",Array({C342.BayUnitsOnBoard(0),C342.BayUnitsOnBoard(1),C342.BayUnitsOnBoard(2),
                                     C342.BayUnitsOnBoard(3),C342.BayUnitsOnBoard(4)})}});
    };
    const auto Equal342=[](const FCart342& C342,const FCart342& D342){
        return C342.RoverPosition==D342.RoverPosition&&C342.CarrierPosition==D342.CarrierPosition&&
            C342.ToolTarget==D342.ToolTarget&&C342.Retract==D342.Retract&&
            C342.Travel==D342.Travel&&C342.ReceiveYaw==D342.ReceiveYaw&&C342.PivotRoll==D342.PivotRoll&&
            C342.LiftHeight==D342.LiftHeight&&C342.GateHeight==D342.GateHeight&&C342.EntryOpening==D342.EntryOpening&&
            C342.Carrier.Index==D342.Carrier.Index&&C342.Carrier.Units==D342.Carrier.Units&&
            C342.Loaded==D342.Loaded&&C342.CarrierVisible==D342.CarrierVisible&&C342.RoverVisible==D342.RoverVisible&&
            C342.Revision==D342.Revision&&C342.RemainingTransfers()==D342.RemainingTransfers()&&
            C342.PendingUnits()==D342.PendingUnits()&&C342.ReceivedThisBatch()==D342.ReceivedThisBatch()&&
            C342.TransferOutbound()==D342.TransferOutbound()&&C342.ClampedMask()==D342.ClampedMask();
    };
    constexpr float Step342=.0625f;
    const FVector3f Clear342(-4.f,0.f,2.f);
    const auto Complete342=[&](FCart342& C342){
        for(int I342=0;I342<2200&&C342.Busy();++I342)C342.Tick(Step342,true,&Clear342);
        return !C342.Busy();
    };
    int Samples342=0;
    const auto Hold342=[&](const char* Name342,FVector3f Feet342){
        if(Has(Log342,Name342))return;
        auto Test342=Walk342;
        auto Next342=Walk342;
        const auto Rest342=Test342.Handling(Bill342);
        Next342.Tick(Step342,true,nullptr);
        Test342.Tick(Step342,true,&Feet342);
        int32 Frozen342=0;
        FString Reason342=Test342.Status();
        for(int I342=0;I342<98;++I342){
            if(I342)Test342.Tick(I342%2?.00625f:.09375f,true,&Feet342);
            if(Test342.Waiting&&Equal342(Walk342,Test342))++Frozen342;
        }
        const auto Pause342=Test342.Handling(Bill342);
        const bool Identical342=Rest342&&Pause342&&N(Rest342,"clock")==N(Pause342,"clock")&&
            I(Rest342,"legs")==I(Pause342,"legs")&&I(Rest342,"step")==I(Pause342,"step");
        auto Row342=Make({{"feet",Array({double(Feet342.X),double(Feet342.Y),double(Feet342.Z)})},
                          {"before",Stamp342(Walk342)},{"unobstructed",Stamp342(Next342)},
                          {"stopped",Stamp342(Test342)},{"checks",Frozen342},{"reason",Reason342},
                          {"clockHeld",Identical342},{"clockChanged",!Equal342(Walk342,Next342)}});
        if(Pause342){
            Set(Row342,"pause",Pause342);
            auto Retry342=Test342;
            Retry342.Finish(Bill342);
            bool Loaded342=Retry342.ResumeHandling(Bill342,Pause342);
            Set(Row342,"resumed",Loaded342);
            if(Loaded342){
                Set(Row342,"reload",Stamp342(Retry342));
                if(Has(Pause342,"quay_belt")){
                    auto Invalid342=Clone(Pause342);
                    Set(Invalid342,"quay_belt",6.0);
                    Retry342.Finish(Bill342);
                    Set(Row342,"rejectOverrun",!Retry342.ResumeHandling(Bill342,Invalid342));
                }
            }
        }
        Test342.Tick(Step342,true,&Clear342);
        Set(Row342,"once",!Test342.Waiting&&Equal342(Test342,Next342));
        Set(Row342,"released",Stamp342(Test342));
        Set(Row342,"terminal",Complete342(Test342));
        Set(Row342,"end",Stamp342(Test342));
        Set(Log342,Name342,Row342);
    };
    for(;Samples342<2200&&Walk342.Busy();++Samples342){
        auto Forecast342=Walk342;
        Forecast342.Tick(Step342,true,nullptr);
        const auto Base342=Walk342.RoverPosition;
        const auto Tip342=Walk342.CarrierPosition;
        const auto Future342=Forecast342.CarrierPosition;
        const auto M342=Forecast342.RoverPosition;
        if(Walk342.LiftHeight<-.8f&&Forecast342.LiftHeight>Walk342.LiftHeight)
            Hold342("rise",FVector3f(6.22f,-1.62f,1.29f));
        if(Walk342.LiftHeight>-1.335f&&Forecast342.LiftHeight<=-1.335f)
            Hold342("bridge",FVector3f(7.86f,-1.63f,.60f));
        if(Forecast342.GateHeight>Walk342.GateHeight)
            Hold342("gate-up",FVector3f(5.18f,0.f,1.02f));
        if(Forecast342.GateHeight<Walk342.GateHeight)
            Hold342("gate-down",FVector3f(5.18f,0.f,-1.02f));
        if(Walk342.CarrierVisible&&FMath::Abs(Tip342.Z)>3.0f&&FMath::Abs(Tip342.X)>.28f&&
           FMath::Abs(Tip342.X)<1.50f&&FMath::Abs(Future342.X-Tip342.X)>.045f){
            const float Sign342=Future342.X>Tip342.X?1.f:-1.f;
            Hold342("push",FVector3f(Tip342.X+Sign342*1.205f,0.f,Tip342.Z));
        }
        if(Walk342.CarrierVisible&&FMath::Abs(Tip342.Z)>1.f&&FMath::Abs(Tip342.Z)<2.6f&&
           FMath::Abs(Future342.Z-Tip342.Z)>.045f){
            const float Sign342=Future342.Z>Tip342.Z?1.f:-1.f;
            Hold342("aisle",FVector3f(Tip342.X+.6f,0.f,Tip342.Z+Sign342*1.331f));
        }
        if(!Walk342.HasCarrier()&&FMath::Abs(Base342.X)<.04f&&Walk342.Retract>.88f&&
           FMath::Abs(Walk342.ToolTarget.X)>1.9f&&Forecast342.Retract<Walk342.Retract)
            Hold342("withdraw",FVector3f(Walk342.ToolTarget.X*.86f,0.f,Base342.Z+1.08f));
        if(!Walk342.HasCarrier()&&FMath::Abs(Base342.Z)>1.90f&&FMath::Abs(Base342.Z)<3.f&&M342.Z>Base342.Z+.05f)
            Hold342("return",FVector3f(.02f,0.f,Base342.Z+1.195f));
        if(Off342&&!Walk342.HasCarrier()&&Walk342.FeedingRack()>0&&
            !Walk342.Received.IsEmpty()&&Walk342.Received.Last().BeltTime>.85f&&M342.X!=Base342.X){
            const float Side342=Walk342.Received.Last().Position.Z>0?-1.f:1.f;
            Hold342("independent",FVector3f(Base342.X,-1.63f,1.30f*Side342));
        }
        if(Base342.X>11.f&&Base342.X<14.f&&M342.X!=Base342.X&&!Has(Log342,"watch")){
            FVector3f Visitor342(6.44f,-1.52f,0.f);
            auto Side342=Walk342;
            Side342.Tick(Step342,true,&Visitor342);
            Set(Log342,"watch",!Side342.Waiting&&Equal342(Side342,Forecast342));
        }
        if(Forecast342.LiftHeight!=Walk342.LiftHeight&&!Has(Log342,"outside")){
            FVector3f Outside342(6.22f,0.f,1.89f);
            auto Side342=Walk342;
            Side342.Tick(Step342,true,&Outside342);
            Set(Log342,"outside",!Side342.Waiting&&Equal342(Side342,Forecast342));
        }
        Walk342=MoveTemp(Forecast342);
    }
    Set(Log342,"reference",Stamp342(Walk342));
    Set(Log342,"ticks",Samples342);
    Set(Log342,"unchanged",Before342==Json(St)&&Before342==Json(G.Session.Data()));
    Packet->SetObjectField(TEXT("yield342"),Log342);
}
