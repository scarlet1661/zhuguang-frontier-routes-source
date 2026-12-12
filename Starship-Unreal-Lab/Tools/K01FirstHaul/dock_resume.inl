// The accounts and hold are committed once by Session. A checkpoint can also
// remember the visual state of the crane. This is strictly display state: it
// cannot apply an order, transfer inventory, or change the saved balance.
int32 FWayfarerCargo::LegIndex() const {
    return Approaching ? 0 : Gripping ? 1 : Returning ? 3 : 2;
}
Map FWayfarerCargo::Handling(const Map& D) const {
    if(CustomRig || !State || S(M(D,"flight"),"dock").IsEmpty() ||
        I(D,"serial")!=I(State,"serial") || S(D,"order_key")!=S(State,"order_key") ||
        !In(S(D,"order_key"),{"relief","greenhouse","meadow_return"}))return {};
    const auto Stage=S(D,"stage");
    if(Stage!=(Outbound?TEXT("settled"):TEXT("rendezvous")) || I(D,"loaded")<=0)return {};
    // Only cargo from this contract, never unrelated trading or repair jobs.
    if(Busy()){
        if(!OnContractMove)return {};
        for(const auto& Job:Jobs){
            if(Job.Outbound!=Outbound)return {};
            for(const auto& Item:Job.Load.Contents)
                if(Item->Values.Num() && S(Item,"role")!=TEXT("contract"))return {};
        }
    }else if(!Outbound || ReceivedThisBatch()!=I(D,"loaded")*4)return {};
    return Make({{"legs",Jobs.Num()},{"step",LegIndex()},{"origin",OriginPending},
        {"index",I(D,"serial")},{"outbound",Outbound},{"waiting",Waiting},
        {"clock",double(LegIndex()==2?Elapsed:ReturnClock)},{"left",PendingUnits()},
        {"stored",ReceivedThisBatch()}});
}
bool FWayfarerCargo::ResumeHandling(const Map& D,const Map& Mark){
    if(!Mark||Busy()||CustomRig||I(Mark,"index")!=I(D,"serial")||I(D,"loaded")<=0 ||
       !In(S(D,"order_key"),{"relief","greenhouse","meadow_return"})||S(M(D,"flight"),"dock").IsEmpty())return false;
    const bool Off=B(Mark,"outbound");
    const int32 Left=I(Mark,"legs"),Step=I(Mark,"step");
    const float AtTime=N(Mark,"clock");
    if(Left<0||Left>5||Step<0||Step>3||!FMath::IsFinite(AtTime)||AtTime<0||AtTime>30||
       (!Left&&!Off)||S(D,"stage")!=(Off?TEXT("settled"):TEXT("rendezvous")))return false;
    // Recreate the old packing plan *only* in a local display copy. Names, case
    // shapes, slots and lengths come from the current game's contract and rigs.
    auto Before=Clone(D);
    Set(Before,"stage",Off?"rendezvous":"loading");
    if(!Off)Set(Before,"loaded",0);
    FWayfarerCargo Trial=*this;
    Trial.ClearWarehouse();
    if(!Trial.Sync(Before)||!Trial.Enqueue(Before,D)||!Trial.Busy()||Left>Trial.Jobs.Num())return false;
    // Seek to a mechanical phase boundary using only the original trajectory.
    // No presentation events, campaign timers or transactions run in this copy.
    for(int i=0;i<5*4 && Trial.Busy();i++){
        if(Trial.Jobs.Num()==Left && Trial.LegIndex()==Step)break;
        const float Duration=(Trial.Approaching||Trial.Returning)?Trial.ReturnDuration():
            Trial.Gripping?.65f:Trial.TripEnd()-(Off?Trial.ReceiptTime():0.f);
        Trial.Tick(Duration,true,nullptr);
    }
    if(Trial.Jobs.Num()!=Left)return false;
    if(Left){
        if(Trial.LegIndex()!=Step)return false;
        if(!B(Mark,"origin"))Trial.Tick(AtTime,true,nullptr);
        if(Trial.Jobs.Num()!=Left||Trial.LegIndex()!=Step)return false;
        Trial.Waiting=B(Mark,"waiting");
    }
    if(Trial.PendingUnits()!=I(Mark,"left")||Trial.ReceivedThisBatch()!=I(Mark,"stored"))return false;
    *this=MoveTemp(Trial);
    Revision++;
    return true;
}
