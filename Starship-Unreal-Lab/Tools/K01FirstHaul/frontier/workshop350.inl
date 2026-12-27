// The centre lists the parts actually drawn by this hull. The detail preview,
// quote and purchase buttons stay with the existing manufacturing panel.
void Workshop350(TSharedRef<SVerticalBox> middle,TSharedRef<SVerticalBox> detail){
    Factory348(middle,detail);
    if(FactoryProduct446!=TEXT("module")&&FactoryProduct446!=TEXT("jump"))return;
    const bool jump350=FactoryProduct446==TEXT("jump");
    const auto economy350=M(Runtime->Game->Session.Data(),"economy");
    const auto proof=Origin350(economy350,jump350);
    if(!proof.OK){Kicker(middle,TEXT("无法核对配件来源"));return;}
    if(!proof.Started&&!proof.Veins.Num())return;
    Ruling(middle,8);
    auto caption=SNew(SHorizontalBox);
    const auto code=proof.Direct?FString(TEXT("港内改装")):proof.Started?
        FString::Printf(TEXT("制造单  %03d"),proof.Order):FString(TEXT("预计领用"));
    caption->AddSlot().FillWidth(1)[WatchLabel(code,23,WFBenchColor::Text)];
    if(proof.Started){
        const bool fitted=proof.Direct||proof.Fit>=0;
        const bool ready=I(M(economy350,"market"),"cycle")>=proof.Due;
        const FString state350=fitted?(proof.Usable?TEXT("使用中"):TEXT("已收存")):(ready?TEXT("待安装"):TEXT("制造中"));
        caption->AddSlot().AutoWidth()[WatchLabel(state350,19,proof.Usable?WFBenchColor::Good:WFBenchColor::Amber)];
    }
    middle->AddSlot().AutoHeight().Padding(0,4)[caption];
    if(proof.Started){
        if(!proof.Direct){
            FString dates=FString::Printf(TEXT("港次   %d 开工    %d 到期"),proof.Begin,proof.Due);
            if(proof.Fit>=0)dates+=FString::Printf(TEXT("    %d 安装"),proof.Fit);
            Kicker(middle,dates);
        }
        Kicker(middle,FString::Printf(TEXT("配件账面 %d CR    %s %d CR    付后余 %d CR"),
            proof.PartsCost,proof.Direct?TEXT("装配费"):TEXT("制造费"),proof.Debit,proof.Money));
    }
    if(!jump350&&(proof.Direct||proof.Fit>=0)&&!proof.Usable)
        Kicker(middle,TEXT("在船舶专长切回冷链，无需再购"),WFBenchColor::Good);
    if(proof.Other)Kicker(middle,FString::Printf(TEXT("其他配件  %d U"),proof.Other));
    for(const auto& vein:proof.Veins){
        Ruling(middle,7);
        const FString hole=vein.Hole?FString::Printf(TEXT(" · %02d 孔"),vein.Hole):FString();
        const auto tag350=FString::Printf(TEXT("矿批 %03d    %s%s"),vein.Batch,UTF8_TO_TCHAR(ZGAssay::Sites[vein.Site].Id),*hole);
        auto row350=SNew(SHorizontalBox);
        row350->AddSlot().FillWidth(1)[WatchLabel(tag350,21,WFBenchColor::Text)];
        row350->AddSlot().AutoWidth()[WatchLabel(FString::Printf(TEXT("%s %d U"),
            proof.Started?TEXT("已用"):TEXT("待用"),vein.Used),20,WFBenchColor::Good)];
        middle->AddSlot().AutoHeight().Padding(0,3)[row350];
        Kicker(middle,FString::Printf(TEXT("原矿 %d U   →   %s %.4f U   →   配件 %d U"),
            vein.Ore,vein.Mill?TEXT("委托"):TEXT("自洗"),vein.Feed/10000.,vein.Made));
        FString loss350=FString::Printf(TEXT("分选损耗 %.4f U    权益 %d%%"),(vein.Loaded-vein.Feed)/10000.,vein.Share);
        if(vein.FaceMetal>vein.Loaded)loss350+=FString::Printf(TEXT("    采弃 %.4f U"),(vein.FaceMetal-vein.Loaded)/10000.);
        Kicker(middle,loss350);
        Kicker(middle,FString::Printf(TEXT("整批成本 %d CR    含制件 %d CR    入厂到领件 %d 秒"),
            vein.Cost,vein.Charge,vein.Picked-vein.Opened));
    }
}