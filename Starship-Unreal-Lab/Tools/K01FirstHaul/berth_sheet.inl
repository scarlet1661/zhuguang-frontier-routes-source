// The projected route can exist without freight. A held quote is not a trip.
TSharedRef<SWidget> OfferColumns(const Map& Item,bool Selected,bool Header){
    const bool Local=!AwayOrders;
    const bool Fit=Header||B(Item,"acceptable");
    const int Need=Header?0:I(Item,"shortfall");
    const auto Rank=Header?0:I(M(Item,"security"),"tier");
    const FString UnitT=Header?TEXT("货量"):FString::Printf(TEXT("%d U"),I(Item,"units"));
    const FString Place=Header?TEXT("送往"):WFEconomy::PortName(S(Item,"destination"));
    const bool Follow=!Header&&S(Item,"id")==TEXT("meadow_return")&&
                    I(WFRegion::Customer(M(Runtime->Game->Session.Data(),"economy")),"playerUnits")>0;
    FString CargoName=Header?TEXT("委托"):S(Item,"name");
    FString Readout=Header?TEXT("航线"):Rank==3?TEXT("高危"):Rank==2?TEXT("警戒"):TEXT("常规");
    FString Income=Header?TEXT("净额 CR"):FString::FromInt(I(M(Item,"invoice"),"net"));
    bool Amount=!Header;
    if(!Header&&S(Item,"id")==TEXT("meadow_return")&&!Fit){
        const auto Message=PortOfferAmount(M(Runtime->Game->Session.Data(),"economy"),Item,false);
        if(!Message.IsEmpty()&&!FChar::IsDigit(Message[0])){Income=Message;Amount=false;}
    }
    if(Follow&&Fit)CargoName+=TEXT("  ·  后续");
    if(!Fit&&Local){
        if(Need>0)Readout=FString::Printf(TEXT("缺 %d U"),Need);
        else Readout=TEXT("暂不可接");
    }
    const auto Ink=Header?WFBenchColor::Secondary:Selected?WFBenchColor::Text:Fit?WFBenchColor::Text:WFBenchColor::Muted;
    const auto Soft=Selected?Ink298(TEXT("ffdf9d")):Fit?WFBenchColor::Secondary:WFBenchColor::Muted;
    const auto Signal=!Fit?(Selected?WFBenchColor::Loss:Ink298(TEXT("d19780"))):Rank>=2?
                     (Rank==3?Ink298(TEXT("eeaa8e")):Ink298(TEXT("e4c581"))):Soft;
    auto Row=SNew(SHorizontalBox);
    Row->AddSlot().FillWidth(.341f).VAlign(VAlign_Center)[WatchLabel(CargoName,Header?16:19,Selected?WFBenchColor::Amber:Ink)];
    Row->AddSlot().FillWidth(.218f).VAlign(VAlign_Center)[WatchLabel(Place,Header?16:17,Soft)];
    Row->AddSlot().FillWidth(.152f).VAlign(VAlign_Center)[WatchLabel(Readout,16,Signal)];
    Row->AddSlot().FillWidth(.111f).VAlign(VAlign_Center).HAlign(HAlign_Right)[WatchLabel(UnitT,Header?16:23,Soft,!Header)];
    Row->AddSlot().FillWidth(.178f).VAlign(VAlign_Center).HAlign(HAlign_Right)[WatchLabel(Income,Amount?24:16,Ink,Amount)];
    return SNew(SBox).Padding(FMargin(14,Header?5:8))[Row];
}
static int PhysicallyOnBoard(const FWayfarerCargo& cargo){
    int count=0;
    for(int j=0;j<5;++j)count+=cargo.BayUnitsOnBoard(j);
    return count;
}
// One line per transfer. Empty return is an active process even when the
// pending quantity has gone to zero. Never count the forks on two sides.
void ParcelGauge(TSharedRef<SVerticalBox> Body){
    auto Cells=SNew(SHorizontalBox);
    for(int j=0;j<3;++j){
        auto Col=SNew(SVerticalBox);
        const auto& C=Runtime->Game->Cargo;
        const bool outgoing=C.TransferOutbound();
        const auto Word=j==0?(outgoing?TEXT("待卸"):TEXT("待取")):j==1?TEXT("车上"):outgoing?TEXT("入库"):TEXT("在船");
        Col->AddSlot().AutoHeight()[WatchLabel(Word,17,WFBenchColor::Secondary)];
        auto Value=Dynamic([this,j](){
            const auto& M=Runtime->Game->Cargo;
            const int Towed=OnTruck(M);
            const int InPlace=M.TransferOutbound()?M.ReceivedThisBatch():PhysicallyOnBoard(M);
            int Units=j==0?FMath::Max(0,M.PendingUnits()-Towed):j==1?Towed:InPlace;
            return FString::Printf(TEXT("%d U"),Units);
        },25);
        Value->SetAutoWrapText(false);
        Value->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this,j](){
            const auto& M=Runtime->Game->Cargo;
            bool inMotion=(j==1&&OnTruck(M)>0);
            return FSlateColor(inMotion?WFBenchColor::Amber:WFBenchColor::Text);
        }));
        Col->AddSlot().AutoHeight().Padding(0,3,0,0)[Value];
        Cells->AddSlot().FillWidth(1.f)[Col];
        if(j!=2)Cells->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,17,0)
            [GaugeRail(1.f,52.f,WFBenchColor::Rule)];
    }
    Ruling(Body,9.f);
    Body->AddSlot().AutoHeight()[Cells];
    Ruling(Body,9.f);
}
