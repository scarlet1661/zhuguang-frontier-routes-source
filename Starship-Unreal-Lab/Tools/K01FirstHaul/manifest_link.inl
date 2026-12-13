// The invoice settles at the counter. The carrier can still be out on the lift.
// Keep both states in sight when switching from the exchange to a freight job.
bool MarketTransfer(TSharedRef<SVerticalBox> Box){
    const auto& Svc=*Runtime->Game;
    if(!Svc.Cargo.Busy()||Svc.Session.Stage()!=TEXT("available"))return false;
    const auto Moves=A(M(Svc.Session.Data(),"economy"),"ledger");
    if(!Moves.Num()||Moves.Last()->Type!=EJson::Object)return false;
    const auto Move=Moves.Last()->AsObject();
    const bool Buying=S(Move,"kind")==TEXT("buy");
    if((!Buying&&S(Move,"kind")!=TEXT("sell"))||Svc.Cargo.TransferOutbound()==Buying)return false;
    if(S(Move,"port")!=Svc.Session.Dock()||I(Move,"qty")<=0)return false;
    auto Card=SNew(SVerticalBox);
    auto Labels=SNew(SHorizontalBox);
    const auto Head=FString::Printf(TEXT("%s %d U   %s"),*WFEconomy::GoodName(S(Move,"good")),I(Move,"qty"),
        Buying?TEXT("已付款"):TEXT("已收款"));
    Labels->AddSlot().FillWidth(1)[WatchLabel(Head,19,WFBenchColor::Text)];
    auto MotionLabel=Dynamic([this](){return TruckStatus(Runtime->Game->Cargo);},19);
    MotionLabel->SetColorAndOpacity(FSlateColor(WFBenchColor::Amber));
    Labels->AddSlot().AutoWidth()[MotionLabel];
    Card->AddSlot().AutoHeight()[Labels];
    ParcelGauge(Card);
    auto Status=Dynamic([this](){
        const auto& Car=Runtime->Game->Cargo;
        if(Car.Waiting)return FString(TEXT("搬运车正在让行，请让出货梯和通道。"));
        if(Car.FinalReturn())return FString(TEXT("空车归位后就能接单。"));
        return FString(TEXT("搬运中，可先挑选下一单。"));
    },17);
    Status->SetColorAndOpacity(FSlateColor(WFBenchColor::Secondary));
    Card->AddSlot().AutoHeight()[Status];
    Box->AddSlot().AutoHeight().Padding(0,12,0,5)[Card];
    return true;
}

bool CargoAtMarket(TSharedRef<SVerticalBox> Box,const Map& Offered){
    auto& Svc=*Runtime->Game;
    if(AwayOrders||Svc.Session.ReadOnly||!Svc.RemoteServices())return false;
    if(Svc.Cargo.Busy())return MarketTransfer(Box);
    const auto Ore=M(M(M(Svc.Session.Data(),"economy"),"hold"),"ore");
    const int Count=I(Ore,"units");
    if(Count<1)return false;
    const auto Stop=Svc.Session.Dock();
    if(Stop!=TEXT("haven") && Stop!=TEXT("relay"))return false;
    const auto Sale=Svc.Session.Quote(TEXT("ore"),Count,false);
    if(!B(Sale,"ok"))return false;
    const int Total=I(Sale,"total"),Margin=I(Sale,"profit");
    auto Card=SNew(SVerticalBox);
    Ruling(Card,8.f);
    auto TradeLine=SNew(SHorizontalBox);
    auto Words=SNew(SVerticalBox);
    Words->AddSlot().AutoHeight()[WatchLabel(FString::Printf(
        TEXT("自营矿料   %d U      成本 %d CR"),Count,I(Ore,"cost")),19,WFBenchColor::Text)];
    if(Stop==TEXT("haven")){
        Words->AddSlot().AutoHeight().Padding(0,5,0,0)[WatchLabel(FString::Printf(
            TEXT("本站收购 %d CR    差价 %+d CR"),Total,Margin),18,
            Margin>0?WFBenchColor::Good:Margin<0?WFBenchColor::Loss:WFBenchColor::Secondary)];
    }else{
        Words->AddSlot().AutoHeight().Padding(0,5,0,0)[WatchLabel(TEXT("已装船，单上余舱已扣除这批货。"),17,WFBenchColor::Secondary)];
    }
    TradeLine->AddSlot().FillWidth(1).VAlign(VAlign_Center)[Words];
    if(Stop==TEXT("haven")){
        TradeLine->AddSlot().AutoWidth().VAlign(VAlign_Center)[BenchButton(TEXT("order:ore-sale"),TEXT("查看卖价"),[this,Chosen=S(Offered,"id")](){
            auto& Now=*Runtime->Game;
            if(Now.Cargo.Busy()||Now.Session.ReadOnly||!Now.RemoteServices()||
               Now.Session.Dock()!=TEXT("haven")||Now.Session.Stage()!=TEXT("available"))return;
            const int Current=I(M(M(M(Now.Session.Data(),"economy"),"hold"),"ore"),"units");
            if(Current<=0)return;
            ReturnOrder=Chosen;
            DockSection=TEXT("market");Good298=TEXT("ore");QuantityChosen=true;Quantity=Current;
            PreviewBenchTrade(Good298,Quantity,false);Rebuild();
        })];
    }
    Card->AddSlot().AutoHeight()[TradeLine];
    Box->AddSlot().AutoHeight()[Card];
    return true;
}
