// A spare-space offer is a view into the exact trade quote, never an order.
void ReturnCoLoad(TSharedRef<SVerticalBox> Box,const Map& Offered){
    auto& GameNow=*Runtime->Game;
    const auto& SessionNow=GameNow.Session;
    if(AwayOrders||SessionNow.ReadOnly||!GameNow.RemoteServices()||GameNow.Cargo.Busy()||
       SessionNow.Dock()!=TEXT("relay")||S(Offered,"destination")!=TEXT("haven")||
       !B(Offered,"acceptable")||I(Offered,"freeAfter")<4)return;
    const auto StateNow=SessionNow.Data();
    if(WFEconomy::Destination(StateNow)!=S(Offered,"destination")||
       I(M(M(M(StateNow,"economy"),"hold"),"ore"),"units")>0)return;
    const auto Price=SessionNow.Quote(TEXT("ore"),4,true);
    if(!B(Price,"ok")||I(Price,"profit")<=0||I(Price,"total")<=0)return;

    auto Footer=SNew(SVerticalBox);
    auto Ticket=SNew(SHorizontalBox);
    auto Copy=SNew(SVerticalBox);
    auto First=SNew(SHorizontalBox);
    First->AddSlot().FillWidth(1).VAlign(VAlign_Center)
        [WatchLabel(TEXT("回程捎货   矿料 4 U"),20,WFBenchColor::Text)];
    First->AddSlot().AutoWidth().VAlign(VAlign_Center)
        [WatchLabel(FString::Printf(TEXT("预计差价   +%d CR"),I(Price,"profit")),18,WFBenchColor::Good)];
    Copy->AddSlot().AutoHeight()[First];
    Copy->AddSlot().AutoHeight().Padding(0,6,0,0)[WatchLabel(FString::Printf(
        TEXT("本站买入 %d CR，启明港预计收购 %d CR。"),I(Price,"total"),I(Price,"total")+I(Price,"profit")),17,WFBenchColor::Secondary)];
    Ticket->AddSlot().AutoWidth()[GaugeRail(3,0,Ink298(TEXT("70caba")))];
    Ticket->AddSlot().FillWidth(1.f).Padding(14,3,0,5)[Copy];
    Footer->AddSlot().AutoHeight().Padding(0,0,0,8)[Ticket];
    auto Link=SNew(SHorizontalBox);
    Link->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(
        FString::Printf(TEXT("两批一起运，余舱 %d U"),I(Offered,"freeAfter")-4),17,WFBenchColor::Secondary)];
    Link->AddSlot().AutoWidth()[BenchButton(TEXT("order:ore-offer"),TEXT("查看买价"),[this,Chosen=S(Offered,"id")](){
        auto& Now=*Runtime->Game;
        if(Now.Cargo.Busy()||Now.Session.ReadOnly||!Now.RemoteServices()||
           Now.Session.Dock()!=TEXT("relay")||Now.Session.Stage()!=TEXT("available"))return;
        ReturnOrder=Chosen;
        DockSection=TEXT("market");Good298=TEXT("ore");QuantityChosen=true;Quantity=4;
        PreviewBenchTrade(Good298,Quantity,true);
        Rebuild();
    })];
    Footer->AddSlot().AutoHeight()[Link];
    Box->AddSlot().FillHeight(1).VAlign(VAlign_Bottom)[Footer];
}
