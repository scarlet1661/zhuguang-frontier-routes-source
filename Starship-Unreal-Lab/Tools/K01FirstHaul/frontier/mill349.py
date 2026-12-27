"""Quote ore at the earliest possible local sale, keeping the actual buyer unbound."""
def install(change,read,unit):
    signature='void Prospect298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){'
    before=read('WayfarerWorkbench298.inl')
    anchor='    const bool raw=l.Phase==SA::Ore;'
    start=before.index(anchor)
    stop=before.index('    }else{\n        auto p=l;SA::Posting d;',start)
    old=before[start:stop]
    assert '按本班价估算' in old and 'p.Phase=SA::Ingot' in old and 'SA::Mill' in old
    change('Workbench298.inl',(signature,unit('mill_offer349.inl')+'\n'+signature),
           (old,'''    const bool raw=l.Phase==SA::Ore;
    auto loadTitle=SNew(SHorizontalBox);
    loadTitle->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(
        FString::Printf(TEXT("%s  %d U"),raw?TEXT("原矿"):TEXT("精矿"),l.Units),26,WFBenchColor::Text)];
    if(raw)loadTitle->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(
        FString::Printf(TEXT("夹杂 %.1f%%"),l.Residue*.01),18,WFBenchColor::Secondary)];
    Right->AddSlot().AutoHeight()[loadTitle];
    Row298(Right,TEXT("售款份额"),FString::Printf(TEXT("%d %%"),l.ShareBP/100),WFBenchColor::Text,true);
    Row298(Right,TEXT("累计成本"),CR298(l.Cost),WFBenchColor::Text,true);
    Row298(Right,TEXT("现卖净得"),CR298(SA::net(l,place,at)-l.Cost),WFBenchColor::Text,true);
    if(raw){
        const auto wash=FRefine349::Preview(l,false,rock,place,at,free);
        const auto mill=FRefine349::Preview(l,true,rock,place,at,free);
        if(wash.Wait&&mill.Wait){
            auto head=SNew(SHorizontalBox);
            head->AddSlot().FillWidth(1)[WatchLabel(TEXT("完工即售 · 预计净得"),18,WFBenchColor::Secondary)];
            head->AddSlot().AutoWidth()[Dynamic([this](){
                const int now=WFEconomy::ProspectTime(Runtime->Game->Session.Data());
                return FString::Printf(TEXT("%d 秒换班"),SA::Period-now%SA::Period);
            },17)];
            Right->AddSlot().AutoHeight().Padding(0,10,0,3)[head];
            auto refineRow=[&](const FRefine349& quote,const TCHAR* name){
                auto row=SNew(SHorizontalBox);
                row->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(
                    FString::Printf(TEXT("%s  %.2f U  /  %d s"),name,quote.Packed.Metal/10000.,quote.Wait),18,WFBenchColor::Text)];
                row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,8,0)[Dynamic([this,quote](){
                    const int now=WFEconomy::ProspectTime(Runtime->Game->Session.Data());
                    return quote.NextShift(now)?FString(TEXT("跨班")):FString();
                },16)];
                row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Dynamic([this,quote](){
                    return CR298(quote.Profit(WFEconomy::ProspectTime(Runtime->Game->Session.Data())));
                },21)];
                Right->AddSlot().AutoHeight().Padding(0,5)[row];
            };
            refineRow(wash,TEXT("自洗"));
            refineRow(mill,TEXT("委托"));
            action(SA::Wash,TEXT("自行分选   ·   0 CR"));
            action(SA::Mill,TEXT("委托精炼   ·   ")+CR298(mill.Fee),cash>=mill.Fee);
        }
'''))
