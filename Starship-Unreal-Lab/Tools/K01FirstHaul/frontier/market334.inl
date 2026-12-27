// Dock actions outlive exactly one offer. On reprice keep the selection and
// quantity, never the old confirmation callback or mouse-down.
Map Restated334;
bool Inactive334=false,RestoreGoods334=false;
bool AtGoods334()const{
    return Bench==EBench::Dock&&DockSection==TEXT("market")&&Runtime.IsValid()&&Runtime->Game&&
        !Runtime->Game->Paused&&!Runtime->Game->ReportOpen&&Runtime->Game->Panel.IsEmpty()&&Folio.IsEmpty();
}
void GoodsFocus334(){
    if(AtGoods334()&&!Inactive334)RequestedKey333=TEXT("good:")+Good298;
}
void MarketActive334(bool Active334){
    Inactive334=!Active334;
    if(!Active334){
        RestoreGoods334=AtGoods334();
        RequestedKey333.Reset();
        for(const auto& Entry334:DockKeys333){
            auto Btn334=Entry334.Value.Pin();
            if(Btn334&&Btn334->GetType()==FName(TEXT("SQuayButton333")))
                StaticCastSharedPtr<SQuayButton333>(Btn334)->Interrupt334();
        }
    }else if(RestoreGoods334){
        RestoreGoods334=false;GoodsFocus334();
    }
}
void LeaveOffer334(){
    TradePanel.Clear();Restated334.Reset();
    if(FreightLens252)FreightLens252->PostTrade=true;
    Rebuild();GoodsFocus334();
}
void SyncOffer334(FWayfarerGameplay& G334){
    const auto Was334=TradePanel.Quote;
    TradePanel.Synchronize(G334);
    if(Restated334!=TradePanel.Quote)Restated334.Reset();
    if(!Was334||TradePanel.Quote||!B(Was334,"ok")||Bench!=EBench::Dock||DockSection!=TEXT("market")||
       Good298!=S(Was334,"good")||S(Was334,"port")!=G334.Session.Dock()||
       G334.Cargo.Busy()||G334.Session.ReadOnly||!G334.RemoteServices())return;
    const int32 Qty334=I(Was334,"qty");
    if(Qty334<=0||Quantity!=Qty334)return;
    TradePanel.Preview(G334,Good298,Qty334,B(Was334,"buying"));
    if(TradePanel.Quote&&B(TradePanel.Quote,"ok"))Restated334=TradePanel.Quote;
    GoodsFocus334();
}
bool OfferEnter334(bool Repeat334){
    if(!AtGoods334()||!TradePanel.Quote||!B(TradePanel.Quote,"ok"))return false;
    if(Repeat334||Inactive334)return true;
    const auto Current334=FSlateApplication::Get().GetUserFocusedWidget(0);
    auto Accept334=DockKeys333.FindRef(TEXT("trade:confirm")).Pin();
    if(Accept334&&Accept334==Current334){
        if(BenchEnter){auto Commit334=BenchEnter;Commit334();return true;}
        return false;
    }
    // Never turn Enter on a quantity control, a card or Cancel into a payment.
    for(const auto& Pair334:DockKeys333){
        auto Btn334=Pair334.Value.Pin();
        if(Btn334&&Btn334==Current334&&!Pair334.Key.StartsWith(TEXT("good:")))return false;
    }
    if(Accept334&&Accept334->IsEnabled())
        FSlateApplication::Get().SetUserFocus(0,Accept334,EFocusCause::Navigation);
    return true;
}
