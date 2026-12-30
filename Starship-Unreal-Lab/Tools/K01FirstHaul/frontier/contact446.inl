FString Keeper446(bool mine446)const{
    if(mine446)return TEXT("范宁");
    const auto* client446=WFCatalog::FindClient(TEXT("meadow_coop"));
    return client446?client446->Contact:FString(TEXT("三号温室"));
}
void ShiftBook446(TSharedRef<SVerticalBox> mid446,TSharedRef<SVerticalBox> side446,const Map& data446,bool mine446){
    Log434.Intake.Open=true;
    if(!WFEconomy::Statement363(data446,Log434)){
        Topic(mid446,TEXT("交接记录未核实"),24);return;
    }
    const auto& log446=Log434.Intake.Partners;
    const auto& place446=mine446?log446.Pit:log446.Nursery;
    const auto& slip446=place446.Recent;
    const auto e446=M(data446,"economy");
    auto units446=[](int n446){return FString::Printf(TEXT("%d U"),n446);};
    auto what446=[](ZGKeeper446::Cargo c446)->FString{
        switch(c446){
            case ZGKeeper446::Pump:return TEXT("三号温室泵件");
            case ZGKeeper446::Parts:return TEXT("工程配件");
            case ZGKeeper446::Food:return TEXT("食品");
            case ZGKeeper446::Harvest:return TEXT("首批收成回运");
            case ZGKeeper446::Ore:return TEXT("矿料回运");
            default:return {};
        }
    };
    Kicker(mid446,mine446?TEXT("石脊采掘队"):TEXT("麦穗合作社  /  三号温室"));
    Topic(mid446,Keeper446(mine446),30);
    Ruling(mid446,9.f);
    if(slip446.Through){
        Kicker(mid446,slip446.Company?TEXT("最近交接  /  船队"):TEXT("最近交接  /  亲送"));
        Topic(mid446,what446(slip446.Item),24);
        const bool back446=slip446.Item==ZGKeeper446::Harvest||slip446.Item==ZGKeeper446::Ore;
        Row298(mid446,back446?TEXT("启明港实收"):TEXT("本港实收"),units446(slip446.Through),WFBenchColor::Good);
        Row298(mid446,slip446.Complete?TEXT("交清"):TEXT("部分到库"),
            FString::Printf(TEXT("第 %d 班  ·  流水 %d"),slip446.Turn,slip446.Line));
    }else Line(mid446,TEXT("还没有你的交接记录"),20);
    if(place446.Deadline){
        Ruling(mid446,10.f);
        Row298(mid446,FString::Printf(TEXT("第 %d 班到期"),place446.Deadline),what446(place446.Missing)+TEXT("  ")+units446(place446.Missed)+TEXT(" 未发"));
        if(place446.Repair.Through)
            Row298(mid446,TEXT("已补齐"),FString::Printf(TEXT("第 %d 班  ·  流水 %d"),place446.Repair.Turn,place446.Repair.Line),WFBenchColor::Good);
    }
    if(place446.due()){
        Kicker(side446,TEXT("船队  /  缺交"),WFBenchColor::Amber);
        Topic(side446,TEXT("先补交，再看班表"),23);
        if(place446.PartsDue)Row298(side446,TEXT("工程配件"),units446(place446.PartsDue),WFBenchColor::Amber);
        if(place446.FoodDue)Row298(side446,TEXT("食品"),units446(place446.FoodDue),WFBenchColor::Amber);
        Ruling(side446,9.f);
        Line(side446,TEXT("本港实收后抵扣。新长约另计。"),18);
    }else if(!place446.shared()){
        Topic(side446,mine446?TEXT("矿班交接"):TEXT("温室交接"),24);
        Line(side446,mine446?TEXT("交清一批配件、食品或回运矿料后，可查当班备料。"):TEXT("交清一批泵件、配件或回运收成后，可查采收单。"),19);
    }else if(mine446){
        auto bins446=WFEconomy::MandateView362(e446);
        const int room446=ZGRegion::space(bins446,ZGRegion::MineOre);
        Kicker(side446,TEXT("当班备料  /  常规开采"));
        Row298(side446,TEXT("配件"),units446(bins446.Qty[ZGRegion::MineParts])+TEXT("  /  需 2"));
        Row298(side446,TEXT("食品"),units446(bins446.Qty[ZGRegion::MineFood])+TEXT("  /  需 1"));
        Row298(side446,TEXT("矿仓空位"),units446(room446)+TEXT("  /  需 6"));
        ZGRegion::Activity act446;
        ZGRegion::produce(bins446,act446);
        Ruling(side446,8.f);
        Row298(side446,TEXT("按现货可采"),units446(act446.Made[ZGRegion::Mine]),WFBenchColor::Good);
    }else{
        Kicker(side446,TEXT("三号温室  /  采收单"));
        Row298(side446,TEXT("食品空位"),units446(log446.Room));
        Row298(side446,TEXT("配件在库"),units446(log446.Filter));
        if(log446.Pending)Row298(side446,TEXT("食品预留"),units446(log446.Pending));
        Ruling(side446,8.f);
        if(S(M(e446,"frontier"),"phase")==TEXT("recovered"))
            Row298(side446,TEXT("现可采收"),units446(log446.CanCut),WFBenchColor::Good);
        else Line(side446,WFEconomy::PortWatch(data446,TEXT("greenhouse"),TEXT("meadow"),false),19);
    }
    BenchAction(TEXT("orders:desk446"),TEXT("查看本港委托"),[this](){FoldDesk();AwayOrders=false;Rebuild();},true,false);
}
