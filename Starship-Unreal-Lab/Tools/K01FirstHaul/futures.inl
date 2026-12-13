// A glance at the next local board while the clamp returns. The paid bill,
// ledger, hold plan and button for issuing a new waybill remain authoritative.
bool ReadingBerthBoard=false;
FString Pencilled, PencilledAt;
int32 PencilledBill=-1;
bool CanReadBerthBoard() const{
    const auto& G=*Runtime->Game;
    return UI.Docked && !G.Session.ReadOnly && G.RemoteServices() &&
        G.Session.Allowed(TEXT("next")) && G.Session.Stage()==TEXT("settled") &&
        In(G.Session.Dock(),{"haven","relay","meadow"});
}
bool SameBerthBill() const{
    auto& Session=Runtime->Game->Session;
    return PencilledAt==Session.Dock()&&I(Session.Data(),"serial")==PencilledBill;
}
void BrowseReceivers(){
    if(!CanReadBerthBoard())return;
    auto& Session=Runtime->Game->Session;
    if(!SameBerthBill())Pencilled.Empty();
    PencilledBill=I(Session.Data(),"serial");PencilledAt=Session.Dock();
    ReadingBerthBoard=true;RepairSection=false;Rebuild();
}
void ComparePumps(TSharedRef<SVerticalBox> Box,const TArray<Map>& Offers,const Map& Offered){
    const auto& GameNow=*Runtime->Game;
    const auto E=M(GameNow.Session.Data(),"economy");
    const auto Id=S(Offered,"id");
    if(AwayOrders||!In(Id,{"greenhouse","relief"})||!B(Offered,"acceptable")||
        !Has(E,"frontier")||GameNow.Session.Dock()!=TEXT("haven"))return;
    const bool AtRelay=Id==TEXT("relief");
    const FString OtherId=AtRelay?TEXT("greenhouse"):TEXT("relief");
    const auto* Alternate=Offers.FindByPredicate([&OtherId](const Map& Q){return S(Q,"id")==OtherId;});
    if(!Alternate||!B(*Alternate,"acceptable"))return;
    const auto Site=WFRegion::Customer(E);
    if(S(Site,"phase")!=TEXT("shortage")||I(Site,"remaining")<=0||B(Site,"bookedSupply"))return;
    const auto A=AtRelay?Offered:*Alternate;
    const auto Bids=AtRelay?*Alternate:Offered;
    if(S(A,"destination")!=TEXT("relay")||S(Bids,"destination")!=TEXT("meadow"))return;
    const auto Cash=I(M(A,"invoice"),"net")-I(M(Bids,"invoice"),"net");
    const auto Room=I(Bids,"freeAfter")-I(A,"freeAfter");
    if(Cash<=0||Room<=0)return;
    auto TextBlock=SNew(SVerticalBox);
    auto LineOne=SNew(SHorizontalBox);
    LineOne->AddSlot().FillWidth(1).VAlign(VAlign_Center)
        [WatchLabel(WFEconomy::PortName(S(*Alternate,"destination"))+TEXT("   ")+S(*Alternate,"name"),19,WFBenchColor::Text)];
    auto Caption=AtRelay?FString::Printf(TEXT("多留 %d U，少赚 %d CR"),Room,Cash):
        FString::Printf(TEXT("多赚 %d CR，多占 %d U"),Cash,Room);
    LineOne->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Caption,18,WFBenchColor::Amber)];
    TextBlock->AddSlot().AutoHeight()[LineOne];
    auto Story=AtRelay?FString::Printf(TEXT("三号温室还缺 %d U 循环泵件。"),I(Site,"remaining")):
        FString(TEXT("中继阵列的值班人员等着这批补给。"));
    TextBlock->AddSlot().AutoHeight().Padding(0,5,0,0)[WatchLabel(Story,17,WFBenchColor::Secondary)];
    auto Blotter=SNew(SHorizontalBox);
    Blotter->AddSlot().AutoWidth()[GaugeRail(3,0,AtRelay?WFBenchColor::Good:Ink298(TEXT("78bde2")))];
    Blotter->AddSlot().FillWidth(1).VAlign(VAlign_Center).Padding(15,6,0,6)[TextBlock];
    auto Other=SNew(SButton).ButtonStyle(&WFBenchColor::Style(EBenchControl::Row,false,false,false))
        .ContentPadding(FMargin(10,5)).HAlign(HAlign_Fill)
        .OnClicked_Lambda([this,OtherId](){
            if(!BlockSeatCommand()){OrderPreview=OtherId;Rebuild();}
            return FReply::Handled();})[Blotter];
    auto Footer=SNew(SVerticalBox);
    Footer->AddSlot().AutoHeight().Padding(0,5,0,4)[WatchLabel(TEXT("另一趟常温货"),16,WFBenchColor::Secondary)];
    Footer->AddSlot().AutoHeight()[Other];
    Box->AddSlot().FillHeight(1.f).VAlign(VAlign_Bottom)[Footer];
}
void BerthBoard(TSharedRef<SVerticalBox> Body){
    const auto Rates=Runtime->Game->Session.BerthQuotes();
    if(!Rates.Num()){
        Line(Body,TEXT("本站暂无合适的委托"),24);
        Line(Body,TEXT("卸完货后可在靠港页查看全部委托。"),18);
        return;
    }
    auto Header=SNew(SHorizontalBox);
    Header->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(TEXT("下一趟"),30,WFBenchColor::Text)];
    Header->AddSlot().AutoWidth().VAlign(VAlign_Bottom)[WatchLabel(TEXT("预览   ·   尚未接单"),18,WFBenchColor::Secondary)];
    Body->AddSlot().AutoHeight().Padding(0,7,0,14)[Header];
    const auto* Focused=Rates.FindByPredicate([this](const Map& Deal){return S(Deal,"id")==Pencilled;});
    const auto Active=Focused?*Focused:Rates[0];
    auto Place=S(Active,"destination");
    ChartWindow(Body,Place,TEXT("送往"),true);
    auto ScrollArea=SNew(SScrollBox);
    Body->AddSlot().AutoHeight().Padding(0,0,0,7)[OfferColumns(Make(),false,true)];
    for(const auto& Deal:Rates){
        const FString Choice=S(Deal,"id");
        const bool Selected=Choice==S(Active,"id");
        auto Item=SNew(SButton).ButtonStyle(&WFBenchColor::Style(EBenchControl::Row,Selected,false,false))
            .HAlign(HAlign_Fill).ContentPadding(0)
            .OnClicked_Lambda([this,Choice](){
                if(!BlockSeatCommand()&&CanReadBerthBoard()&&SameBerthBill()){
                    Pencilled=Choice;
                    Rebuild();
                }
                return FReply::Handled();})[SelectedContent(OfferColumns(Deal,Selected,false),Selected,EBenchControl::Row)];
        ScrollArea->AddSlot().Padding(0,1)[Item];
    }
    Body->AddSlot().FillHeight(1.f)[ScrollArea];
    Ruling(Body,8.f);
    auto Foot=SNew(SHorizontalBox);
    Foot->AddSlot().FillWidth(1.f)[WatchLabel(B(Active,"cold")?TEXT("冷藏"):TEXT("常温"),19,WFBenchColor::Secondary)];
    Foot->AddSlot().AutoWidth()[WatchLabel(FString::Printf(TEXT("接单后余舱   %d U"),I(Active,"freeAfter")),19,WFBenchColor::Text)];
    Body->AddSlot().AutoHeight().Padding(0,4,0,6)[Foot];
    PortStory(Body,S(Active,"id"));
}
