// 115. A signed order is one figure. A load of one's own that is sold elsewhere is a range, dated with the shift it goes by.
static FString Heard115(const Map& span){
    const int at=I(span,"asof");
    return at?FString::Printf(TEXT("第 %d 班行情"),at):FString(TEXT("首班行情"));
}
TSharedRef<SWidget> Between115(const FString& name,const FString& low,const FString& high,const FString& unit,FLinearColor ink){
    auto line=SNew(SHorizontalBox)+SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(name,18,WFBenchColor::Secondary)];
    if(low!=high){
        line->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(STextBlock).Text(T(low)).Font(FigureFace(26)).ColorAndOpacity(ink)];
        line->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(9,0)[WatchLabel(TEXT("至"),18,ink)];
    }
    line->AddSlot().AutoWidth().VAlign(VAlign_Center)[In(unit,{"CR","U"})?Figure(high,unit,26,ink):
        StaticCastSharedRef<SWidget>(SNew(STextBlock).Text(T(high+TEXT(" ")+unit)).Font(FigureFace(26)).ColorAndOpacity(ink))];
    return line;
}
void Range115(TSharedRef<SVerticalBox> pane,const FString& name,const FString& low,const FString& high,const FString& unit,FLinearColor ink){
    pane->AddSlot().AutoHeight().Padding(0,SheetPlan.Tight?4.f:7.f)[Between115(name,low,high,unit,ink)];
}
// Income over cost. Amber as long as it can still turn into a loss.
void Swing115(TSharedRef<SVerticalBox> pane,const FString& name,int low,int high){
    Range115(pane,name,GroupCR(low,true),GroupCR(high,true),TEXT("CR"),
        high<0?WFBenchColor::Loss:low<0?WFBenchColor::Amber:high?WFBenchColor::Good:WFBenchColor::Secondary);
}
void Room115(TSharedRef<SVerticalBox> pane,const Map& span,int qty){
    const int fit=I(span,"fit");
    if(fit<qty)Row298(pane,fit?TEXT("到港可能只收"):TEXT("收货仓"),fit?FString::Printf(TEXT("%d U"),fit):FString(TEXT("可能已满")),WFBenchColor::Amber,true);
}
// Beside the fixed pay of a signed order: what the pilot's own goods aboard may bring at the same port.
void OwnLoad115(TSharedRef<SVerticalBox> pane,const Map& E,const FString& port){
    int low=0,high=0;Map heard;bool shortRoom=false;
    for(const auto& good:Goods298()){
        const auto lot=M(M(E,"hold"),TCHAR_TO_UTF8(*good));
        const auto span=WFEconomy::Span115(E,port,good,I(lot,"units"),good==TEXT("medicine")?N(lot,"quality"):100.);
        if(!span)continue;
        shortRoom|=I(span,"fit")<I(lot,"units");
        if(!heard||I(span,"asof")<I(heard,"asof"))heard=span;
        low+=I(span,"low")-I(lot,"cost");high+=I(span,"high")-I(lot,"cost");
    }
    if(!heard)return;
    if(shortRoom)Row298(pane,TEXT("自营货"),TEXT("到港可能收不完"),WFBenchColor::Amber,true);
    else Swing115(pane,TEXT("自营货预估差价"),low,high);
    pane->AddSlot().AutoHeight().HAlign(HAlign_Right)[WatchLabel(Heard115(heard),16,WFBenchColor::Secondary)];
}
