// ZG-DESK-114. One line, alive without a rebuild. A page or the menu holds the ship and not the clock, so there the line says so.
TSharedRef<SWidget> Clock114(bool Held,bool Plate=false){
    const float Edge=Plate?9.f:0.f;
    auto Pair=SNew(SHorizontalBox);
    if(Plate)Pair->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(Edge,0,7,0)
        [SNew(STextBlock).Text(T(TEXT("正在重连"))).Font(Style(19)).ColorAndOpacity(WFBenchColor::Amber)
         .Visibility_Lambda([](){return WFLane::Silent114()?EVisibility::HitTestInvisible:EVisibility::Collapsed;})];
    Pair->AddSlot().FillWidth(1.f).VAlign(VAlign_Center).Padding(Edge,0,0,0)
        [SNew(STextBlock).Text_Lambda([this,Held](){return T(Held?Due114.Name+(Due114.Frozen?TEXT(" · 已暂停"):TEXT(" · 计时中")):Due114.Name);})
         .Font(Style(19)).ColorAndOpacity(WFBenchColor::Secondary)];
    Pair->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(16,0,Edge,0)
        [SNew(STextBlock).Text_Lambda([this](){return T(Due114.Figure());}).Font(Style(20))
         .ColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){return FSlateColor(Due114.Soon()?WFBenchColor::Amber:WFBenchColor::Text);}))];
    TSharedRef<SWidget> Face=Pair;
    if(Plate)Face=NavEdge(Pair,WFBenchColor::ELeaf::Strip,FMargin(6,6));
    return SNew(SBox).Visibility_Lambda([this,Held](){
        return Due114.Left>0&&(Held||Due114.Shown)?EVisibility::HitTestInvisible:EVisibility::Collapsed;})[Face];
}
