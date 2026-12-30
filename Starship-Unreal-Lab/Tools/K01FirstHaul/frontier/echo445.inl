void EchoCard445(TSharedRef<SVerticalBox> mid,const FWhiteLine445& view,bool indexed){
    Kicker(mid,indexed?TEXT("中继原图   /   白线标的是亮度"):TEXT("砾环短讯   /   旧图上的两道白线"));
    Topic(mid,TEXT("白线下，回波也一样？"),29);
    auto pair445=SNew(SHorizontalBox);
    for(int i=0;i<2;++i){
        const auto& sample=view.Point[i];
        const int echo=view.Echo(i);
        const FLinearColor ink=i?WFBenchColor::Amber:WFBenchColor::Good;
        auto station=SNew(SVerticalBox);
        const FString code=i?TEXT("E04"):TEXT("B03");
        Row298(station,code,echo<0?FString(TEXT("未知")):FString::Printf(TEXT("回波  %d / 100"),echo),echo<0?WFBenchColor::Secondary:ink);
        auto gauge=SNew(SHorizontalBox);
        if(echo>0)gauge->AddSlot().FillWidth(float(echo))[GaugeRail(0,6,ink)];
        gauge->AddSlot().FillWidth(echo>=0?float(100-echo):100.f)[GaugeRail(0,6,Ink298(TEXT("364552")))];
        station->AddSlot().AutoHeight().Padding(0,1,0,4)[gauge];
        if(echo>=0){
            const auto core=ZGStrata::body(sample);
            Kicker(station,FString::Printf(TEXT("第 %02d 层     钻位 %02d"),sample.Face+1,sample.Line));
            Row298(station,TEXT("夹杂"),FString::Printf(TEXT("%.1f%%"),core.Waste*.01));
            Row298(station,TEXT("硬度"),FString::Printf(TEXT("%d 级"),core.Hard));
        }else Kicker(station,TEXT("未留样"));
        pair445->AddSlot().FillWidth(1.f).Padding(i?16.f:0,0,i?0:16.f,0)[station];
    }
    mid->AddSlot().AutoHeight()[pair445];
    Ruling(mid,7);
    const int observed=view.Match();
    if(observed){
        const int difference=ZGStrata::diff(view.Echo(0),view.Echo(1));
        Row298(mid,view.Archive?TEXT("上次取芯"):TEXT("本次取芯"),difference?
            FString::Printf(TEXT("回波相差 %d 点"),difference):FString(TEXT("回波一致")),WFBenchColor::Text);
    }else Row298(mid,TEXT("回波对照"),TEXT("未知"),WFBenchColor::Secondary);
}
void OpenEcho445(){
    FoldDesk();FieldTab=3;PlateNorth=false;FieldReply.Empty();
    if(DockSection==TEXT("field"))Rebuild();
    else DockPage(TEXT("field"));
}
