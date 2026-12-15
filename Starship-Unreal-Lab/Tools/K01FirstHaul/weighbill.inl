// The manifest describes reserved volume, never the physical rack. Mixed
// cargo, an upgraded hold and a partly committed batch share this same scale.
void ExpectedHold(TSharedRef<SVerticalBox> Sheet,const Map& Q,int Capacity,bool Away){
    const bool Fits=!Away&&!B(Q,"settled")&&!I(Q,"shortfall")&&(B(Q,"acceptable")||B(Q,"active"));
    const int Units=I(Q,"units"),Free=I(Q,"freeAfter"),Used=Capacity-Units-Free;
    auto Head=SNew(SHorizontalBox);
    Head->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(B(Q,"cold")?TEXT("冷藏"):TEXT("常温"),19,WFBenchColor::Secondary)];
    Head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(16,0)[WatchLabel(FString::Printf(TEXT("%d U"),Units),26,WFBenchColor::Text,true)];
    const bool Show=Fits&&Capacity>0&&Used>=0&&Free>=0&&Units>0;
    if(Show){
        Head->AddSlot().FillWidth(1.f).HAlign(HAlign_Right).VAlign(VAlign_Center)
            [WatchLabel(B(Q,"active")?TEXT("预留后余舱"):TEXT("接单后余舱"),18,WFBenchColor::Secondary)];
        Head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)[WatchLabel(FString::Printf(TEXT("%d U"),Free),26,WFBenchColor::Text,true)];
    }
    Sheet->AddSlot().AutoHeight().Padding(0,3,0,4)[Head];
    if(!Show)return;
    // One cell per U, with both the amount and the spare space printed above.
    auto Bar=SNew(SHorizontalBox);
    for(int I0=0;I0<Capacity;++I0){
        auto Ink=I0<Used?Ink298(TEXT("a0b5c1")):I0<Used+Units?WFBenchColor::Amber:Ink298(TEXT("385569"));
        Bar->AddSlot().FillWidth(1).Padding(0,0,I0+1==Capacity?0.f:2.f,0)[GaugeRail(0,9,Ink)];
    }
    Sheet->AddSlot().AutoHeight().Padding(0,0,0,10)[Bar];
    if(Used>0)Sheet->AddSlot().AutoHeight()[WatchLabel(FString::Printf(TEXT("另占 %d U"),Used),17,WFBenchColor::Secondary)];
}
void AccountTotal(TSharedRef<SVerticalBox> Sheet,const FString& Caption,int32 Value,bool Paid,const Map& Estimate=Map()){
    const auto Ink=Ink298(TEXT("102634")),Soft=Ink298(TEXT("324b57"));
    auto Body=SNew(SVerticalBox);
    if(Estimate.IsValid()&&Has(Estimate,"gross")&&Has(Estimate,"service")){
        auto Terms=SNew(SHorizontalBox);
        Terms->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("报酬"),17,Soft)];
        Terms->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)[WatchLabel(CR298(I(Estimate,"gross")),22,Ink,true)];
        Terms->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center)[WatchLabel(TEXT("服务费"),17,Soft)];
        Terms->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)[WatchLabel(CR298(-I(Estimate,"service")),22,Ink,true)];
        Body->AddSlot().AutoHeight()[Terms];
        Body->AddSlot().AutoHeight().Padding(0,9,0,7)[GaugeRail(0,1.f,Ink298(TEXT("9baba9")))];
    }
    auto Total=SNew(SHorizontalBox);
    Total->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(Caption,20,Ink)];
    Total->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Paid?FString::Printf(TEXT("%+d"),Value):FString::FromInt(Value),39,Ink,true)];
    Total->AddSlot().AutoWidth().Padding(9,0,0,5).VAlign(VAlign_Bottom)[WatchLabel(TEXT("CR"),21,Ink,true)];
    Body->AddSlot().AutoHeight()[Total];
    Sheet->AddSlot().AutoHeight().Padding(0,12,0,9)[SNew(SOverlay)
        +SOverlay::Slot()[SNew(WFBenchColor::SPlate).Section(Paid?WFBenchColor::ELeaf::Paid:WFBenchColor::ELeaf::Quote)]
        +SOverlay::Slot().Padding(20,13,20,12)[Body]];
}
