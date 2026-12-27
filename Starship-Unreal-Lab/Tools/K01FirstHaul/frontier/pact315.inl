// Delivery is independent of the order's departure window. A returning ship
// still has Freight, and Depart/Served can outlive a change of mandate.
struct FPact315 {
    int Pending=0,Flying=0,Received=0,Released=0,Due=0,ETA=0;
};
static FPact315 Pact315(const ZGCharter::Book& book,bool lockedLoad){
    FPact315 info;
    info.Pending=book.Pledged;
    info.Due=book.Expiry;
    if(lockedLoad&&book.Mode==ZGCharter::InTransit){
        info.Flying=book.Freight;
        info.ETA=book.Until;
    }
    info.Received=book.Served*book.Plan.Units-info.Flying;
    info.Released=(3-book.Served)*book.Plan.Units-info.Pending;
    return info;
}
static FString Cutoff315(int shift){
    return FString::Printf(TEXT("最迟第 %d 班发出"),shift);
}
static FString Window315(int shift){
    return Cutoff315(shift)+TEXT("  ·  逾期停航");
}
static int Expires315(int shift){return shift+CHARTER_PERIOD;}
static int Signed315(int previous,int action){
    using namespace ZGCharter;
    if(action==Contract)return 1;
    return action==Release||action==Commission||action==Reassign?0:previous;
}
