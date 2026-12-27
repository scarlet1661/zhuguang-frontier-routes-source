// The crew pane is persistent. Never carry a click over a hire, a payment,
// a vessel handover or a change of authority, even if the watch is idle.
static FString RosterStamp360(const Map& d){
    const auto c=M(d,"engineer"),e=M(d,"economy");
    return FString::Printf(TEXT("%s|%d|%d|%d|%d|%d|%d|%d|%d"),
        *WFFleet::Active(e),I(c,"employment"),int(B(c,"employed")),I(c,"leg"),
        I(c,"paid"),int(B(c,"assist")),int(B(c,"parts")),I(c,"budget"),I(M(e,"watch"),"rev"));
}
bool StillHere360(const FString& stamp){
    if(!Runtime.IsValid()||!Runtime->Game)return false;
    if(RosterStamp360(Runtime->Game->Session.Data())==stamp)return true;
    WatchReply=TEXT("船员状态已变，请重新选择");
    Rebuild();return false;
}
void WageRow360(TSharedRef<SVerticalBox> box,const Map& d){
    const auto c=M(d,"engineer");
    const int leg=I(c,"leg"),hire=I(c,"employment"),held=I(c,"escrow");
    if(held>0){
        Row298(box,FString::Printf(TEXT("第 %d 程 · 已预留"),leg),CR298(held),WFBenchColor::Amber,true);
        return;
    }
    // Leg ids are lifetime counters. A previous employee's paid leg
    // must not be attributed to the current one.
    const auto& rows=A(M(d,"economy"),"ledger");
    FString paidAt;
    for(int k=rows.Num()-1;k>=0;--k){
        const auto entry=rows[k]->AsObject();
        if(I(entry,"employment")!=hire)continue;
        const auto kind=S(entry,"kind");
        if(kind==TEXT("crew_hire"))break;
        if(I(entry,"leg")!=leg)continue;
        if(kind==TEXT("crew_paid"))paidAt=S(entry,"port");
        if(kind==TEXT("crew_reserve")&&!paidAt.IsEmpty()){
            const bool back=S(entry,"origin")==paidAt;
            Row298(box,FString::Printf(TEXT("第 %d 程 · %s"),leg,back?TEXT("折返结清"):TEXT("已结清")),
                   CR298(-I(entry,"delta")),WFBenchColor::Good,true);
            return;
        }
    }
    Row298(box,TEXT("本次签约"),TEXT("尚未出港"));
}
