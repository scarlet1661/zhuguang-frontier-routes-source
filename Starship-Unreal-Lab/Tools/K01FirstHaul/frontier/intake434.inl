// Reconciliation has already checked the economic action. Observe the receiving
// bin at that instant, never a later balance or an unsigned reservation.
static int requirement434(int slot){
    return slot==ZGRegion::HubOre?4:slot==ZGRegion::FarmParts?1:
           slot==ZGRegion::MineParts?2:slot==ZGRegion::MineFood?1:0;
}
static void arrival434(ZGIntake434::Journal& entries,ZGIntake434::Source who,int slot,
                       const FString& id,int turn,int row,int before,int qty){
    // One recipe's *material*, not a promise of an output or a reward.
    const int need=requirement434(slot);
    entries.add(who,Key(Site[slot]),Key(Good[slot]),id,turn,row,0,qty,before,before+qty,need);
}
static int service434(const Map& E){
    const auto r=Dispatch::watch(E);
    return I(r,"water")+I(r,"food")+I(r,"medicine");
}
static void personal434(ZGIntake434::Journal& notes,const Map& E,const Map& item,int line,int oldParts=-1){
    const auto port=S(item,"port"),receiver=S(item,"receiver"),order=S(item,"order");
    const int begin=I(item,"from"),end=I(item,"to"),n=end-begin;
    const bool sale=S(item,"kind")==TEXT("trade_rack");
    const FString id=sale?FString::Printf(TEXT("M%d"),I(item,"shipment")):S(item,"id");
    const int turn=I(M(E,"district"),"shift");
    int after=0,racked=n,need=0;
    FString label;
    if(receiver==TEXT("watch")){
        label=TEXT("watch");after=service434(E);
    }else if(receiver==TEXT("house3")){
        label=TEXT("parts");after=I(Dispatch::farm(E),"parts");racked=I(item,"spare");
    }else if(sale||receiver==TEXT("district")){
        const int slot=sale?index(port,S(item,"good")):booked(order);
        if(slot>=0){
            label=Key(Good[slot]);after=I(rack(E,slot),Id[slot]);
            if(Has(item,"irrigation"))racked=I(item,"irrigation");
            need=requirement434(slot);
        }else{
            label=sale?S(item,"good"):receiver;
            after=Count(TradeInventory(E,port),label);
            if(oldParts>=0)racked=after-oldParts;
        }
    }else{
        label=receiver;after=Dispatch::quantity(E,port,label);
    }
    notes.add(ZGIntake434::Pilot,port,label,id,turn,line,begin,end,after-racked,after,need);
}
