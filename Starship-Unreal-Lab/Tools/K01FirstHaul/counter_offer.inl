// Cargo on the pilot's own account is still theirs after the client signs.
// Use the counter's existing price, stock and stale-quote checks. A price look
// must not refresh local contracts or mint an extra cycle.
bool CanReadOreBid() const{
    const auto& Desk=*Runtime->Game;
    const auto& Account=Desk.Session;
    if(Desk.Cargo.Busy()||!Desk.RemoteServices()||Account.ReadOnly||
        Account.Stage()!=TEXT("settled")||Account.Dock()!=TEXT("haven")||
        S(M(Account.Data(),"receipt"),"id")!=Account.ContractId())return false;
    const int32 Qty=I(M(M(M(Account.Data(),"economy"),"hold"),"ore"),"units");
    return Qty>0&&B(Account.Quote(TEXT("ore"),Qty,false),"ok");
}
void OpenOreBid(){
    if(!CanReadOreBid())return;
    auto& Desk=*Runtime->Game;
    const int32 Qty=I(M(M(M(Desk.Session.Data(),"economy"),"hold"),"ore"),"units");
    Switch298(EBench::Dock);
    if(Bench!=EBench::Dock)return;
    DockPage(TEXT("market"));
    Good298=TEXT("ore");QuantityChosen=true;Quantity=Qty;
    PreviewBenchTrade(Good298,Qty,false);
    Rebuild();
}
bool BidFromReceipt() const{
    return DockSection==TEXT("market")&&Good298==TEXT("ore")&&
        Runtime->Game->Session.Stage()==TEXT("settled")&&Runtime->Game->Session.Dock()==TEXT("haven")
        &&Runtime->Game->StationService.IsEmpty()&&TradePanel.Good==Good298&&!TradePanel.Buying;
}
