ZGHistory363::Archive StatementBook363;
int Vessel363=0,Route363=0,Trip363=-1;
void StatementPage363(TSharedRef<SVerticalBox> mid363,TSharedRef<SVerticalBox> side363,const Map& data363,
                       const ZGCharter::Book& current363,const Map& journal363){
    if(!WFEconomy::Statement363(data363,StatementBook363)||StatementBook363.Ships.IsEmpty()){
        Kicker(mid363,TEXT("分船账未核平"),WFBenchColor::Amber);
        return;
    }
    const auto& ships363=StatementBook363.Ships;
    Vessel363=FMath::Clamp(Vessel363,0,ships363.Num()-1);
    const auto& vessel363=ships363[Vessel363];
    Route363=FMath::Clamp(Route363,0,vessel363.Routes.Num()-1);
    const auto& route363=vessel363.Routes[Route363];
    auto money363=[](int n363){return GroupCR(n363,true)+TEXT(" CR");};
    auto amount363=[](int n363){return GroupCR(n363)+TEXT(" CR");};
    auto accent363=[](int n363){return n363<0?WFBenchColor::Loss:WFBenchColor::Good;};
    auto select363=[this](TSharedRef<SVerticalBox> parent363,FString id363,FString title363,
                           int pos363,int n363,TFunction<void(int)> set363){
        auto strip363=SNew(SHorizontalBox);
        strip363->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(title363,20,WFBenchColor::Text)];
        if(n363>1){
            strip363->AddSlot().AutoWidth().Padding(0,0,9,0).VAlign(VAlign_Center)
                [WatchLabel(FString::Printf(TEXT("%d / %d"),pos363+1,n363),17,WFBenchColor::Secondary)];
            for(int k363:{-1,1})strip363->AddSlot().AutoWidth().Padding(2,1)[SNew(SBox).WidthOverride(54)
                [BenchButton(id363+(k363<0?TEXT("-"):TEXT("+")),k363<0?TEXT("‹"):TEXT("›"),
                [this,set363,pos363,k363,n363](){set363((pos363+n363+k363)%n363);Rebuild();})]];
        }
        parent363->AddSlot().AutoHeight().Padding(0,2,0,6)[strip363];
    };
    select363(mid363,TEXT("co:hull363"),FreightShip298(vessel363.Id),Vessel363,ships363.Num(),
        [this](int value363){Vessel363=value363;Route363=0;Trip363=-1;});
    const auto& all363=vessel363.Sum;
    LeadAmount(mid363,FString::Printf(TEXT("本船已实现    %d 趟 · %d U"),all363.Count,all363.Units),
        GroupCR(all363.profit(),true),TEXT("CR"),accent363(all363.profit()),44);
    Row298(mid363,TEXT("货款"),amount363(all363.Sales));
    Row298(mid363,TEXT("货本"),money363(-all363.Goods));
    Row298(mid363,TEXT("船员"),money363(-all363.Payroll));
    if(all363.Hire)Row298(mid363,TEXT("租船"),money363(-all363.Hire));
    if(all363.Lease)Row298(mid363,TEXT("仓租"),money363(-all363.Lease));
    if(all363.Plant)Row298(mid363,TEXT("扩建"),money363(-all363.Plant));
    if(all363.Liquidation)Row298(mid363,TEXT("清仓损益"),money363(all363.Liquidation));
    Ruling(mid363,8);
    Row298(mid363,TEXT("转入 / 转回"),FString::Printf(TEXT("%lld / %lld CR"),all363.WalletIn,all363.WalletOut));
    if(current363.Active&&S(journal363,"target")==vessel363.Id){
        if(current363.Basis)Row298(mid363,TEXT("存货成本"),amount363(current363.Basis));
        if(current363.Mode==ZGCharter::InTransit){
            Row298(mid363,TEXT("在途货本与费用"),amount363(current363.Bought+current363.Wages));
            Row298(mid363,TEXT("待签收"),amount363(current363.Sold));
        }
    }
    select363(side363,TEXT("co:route363"),FString(FreightLine298(route363.Lane)),Route363,vessel363.Routes.Num(),
        [this](int value363){Route363=value363;Trip363=-1;});
    Row298(side363,FString::Printf(TEXT("全线 %d 趟"),route363.Sum.Count),money363(route363.Sum.profit()),accent363(route363.Sum.profit()));
    if(route363.Issue){
        const FString reason363=route363.Issue<0?
            FString::Printf(TEXT("%s亏 %d CR"),route363.Issue==-1?TEXT("清仓"):TEXT("交付"),route363.Loss):
            FString(MandateWhy298(route363.Issue));
        Row298(side363,FString::Printf(TEXT("首次异常 · 第 %d 班"),route363.At),reason363,WFBenchColor::Amber);
        Kicker(side363,FString::Printf(TEXT("流水 #%d"),route363.Line));
    }
    Ruling(side363,8);
    const auto& trips363=route363.Trips;
    if(trips363.IsEmpty()){Kicker(side363,TEXT("尚无签收"));return;}
    const int count363=trips363.Num();
    const int idx363=Trip363<0?count363-1:FMath::Clamp(Trip363,0,count363-1);
    const auto& slip363=trips363[idx363];
    select363(side363,TEXT("co:trip363"),TEXT("回单"),idx363,count363,
        [this,count363](int value363){Trip363=value363==count363-1?-1:value363;});
    Row298(side363,FString::Printf(TEXT("第 %d → %d 班"),slip363.Start,slip363.End),
        FString::Printf(TEXT("%d U  ·  #%d"),slip363.Units,slip363.Line));
    Row298(side363,slip363.Locked?TEXT("锁价货款"):TEXT("货款"),amount363(slip363.Sales));
    Row298(side363,TEXT("货本"),money363(-slip363.Cost));
    Row298(side363,TEXT("船员"),money363(-slip363.Payroll));
    if(slip363.Hire)Row298(side363,TEXT("租船"),money363(-slip363.Hire));
    Row298(side363,TEXT("本趟净利"),money363(slip363.profit()),accent363(slip363.profit()));
    if(count363>1){
        const bool first363=idx363==0;
        side363->AddSlot().AutoHeight().Padding(0,6)[BenchButton(TEXT("co:edge363"),
            first363?TEXT("最新一趟"):TEXT("最早一趟"),[this,first363](){Trip363=first363?-1:0;Rebuild();})];
    }
}
