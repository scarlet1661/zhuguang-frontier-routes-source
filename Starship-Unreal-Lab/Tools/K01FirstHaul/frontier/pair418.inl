// Port desk. Only the itinerary is retained in this widget. Every cost,
// obstruction and available bay is recalculated from the current save.
struct FRun418 {
    FString Job,From,To;
    int Units=0;
    bool operator==(const FRun418& r)const{return Job==r.Job&&From==r.From&&To==r.To&&Units==r.Units;}
};
FRun418 Kept418;
int Lens418=0,Parcel418=0;
bool Bays418=false;
void Toggle418(TSharedRef<SVerticalBox> mid){
    mid->AddSlot().AutoHeight().Padding(0,4)[BenchButton(TEXT("yard:bays"),Bays418?TEXT("任务对照"):TEXT("货位与船装"),
        [this](){Bays418=!Bays418;Rebuild();},true,false,false,false,EBenchControl::Tab,17)];
}
static FString Plain418(FString s){
    s.RemoveFromEnd(TEXT("。"));
    return s;
}
static FString Parts418(const Map& econ,const FString& id){
    ZGBus::Assembly bus;
    bus.Hardware=I(M(M(econ,"rigs"),TCHAR_TO_UTF8(*id)),"rack");
    TArray<FString> parts;
    if(WFEconomy::Level(econ,TEXT("hold")))parts.Add(TEXT("扩容"));
    if(WFEconomy::Level(econ,TEXT("insulation")))parts.Add(TEXT("隔热"));
    if(WFShipProfile::Current(econ)==TEXT("cold_chain"))parts.Add(TEXT("冷链"));
    if(WFManufacturing::OwnedJump(econ))parts.Add(TEXT("跃迁组件"));
    for(int i=0;i<3;++i)if(bus.slot(i))parts.Add(Device298(bus.slot(i)));
    return FString::Join(parts,TEXT("、"));
}
static FString Care418(const Map& state){
    const double a=WFDriveDamage::Capacity(state,false),b=WFDriveDamage::Capacity(state,true);
    if(a>=1.&&b>=1.)return {};
    return FString::Printf(TEXT("推力   左 %d%%    右 %d%%"),int32(FMath::RoundToInt(a*100.)),int32(FMath::RoundToInt(b*100.)));
}
void Leaving418(TSharedRef<SVerticalBox> pane,const Map& state){
    auto e=M(state,"economy");
    const auto hull=WFFleet::Active(e);
    const auto gear=Parts418(e,hull);
    const auto care=Care418(state);
    Ruling(pane,7);
    Kicker(pane,VesselName463(WFFleet::Model(e))+TEXT("   留在")+WFEconomy::PortName(S(M(state,"flight"),"dock")));
    if(!gear.IsEmpty())Line(pane,gear,18);
    if(!care.IsEmpty())Kicker(pane,care,WFBenchColor::Amber);
    if(I(e,"repair_kits")||I(e,"pump_cores"))
        Kicker(pane,FString::Printf(TEXT("维修包 %d    泵芯 %d"),I(e,"repair_kits"),I(e,"pump_cores")));
    if(Has(e,"district")&&WFFleet::Model(e)==TEXT("kestrel_k01"))
        Kicker(pane,TEXT("换回红隼可继续采样"),WFBenchColor::Amber);
}
void Pair418(TSharedRef<SVerticalBox> mid,TSharedRef<SVerticalBox> side,const Map& fleet,const FString& focus){
    auto& g=*Runtime->Game;
    const auto d=g.Session.Data(),e=M(d,"economy");
    const auto ships=M(fleet,"ships");
    const FString live=WFFleet::Active(e),port=g.Session.Dock();
    FString hawk,owl;
    for(const auto& it:ships->Values){
        const FString id(it.Key);
        FString& found=(S(it.Value->AsObject(),"model")==TEXT("snowowl_c03"))?owl:hawk;
        if(found.IsEmpty()||id==focus||(found!=focus&&id==live))found=id;
    }
    if(hawk.IsEmpty())return;
    const int freight=WFEconomy::Units(e);
    const bool sampling=Has(e,"district");
    if((Lens418==3&&!sampling)||(Lens418==5&&Kept418.Job.IsEmpty()))Lens418=0;
    FRun418 route;
    route.From=port;
    route.To=WFEconomy::Destination(d);
    if(Lens418==5)route=Kept418;
    else if(Lens418==4){
        route.Job=TEXT("loose");
        route.Units=Parcel418>0?Parcel418:freight>0?freight:28;
    }else if(Lens418==3){
        route.Job=TEXT("core");
        route.To=TEXT("belt_mine");
    }else{
        route.Job=Lens418==1?TEXT("industrial_bulk"):Lens418==2?TEXT("cold_bulk"):
            (g.Session.Stage()==TEXT("available")&&WFCatalog::FindContract(OrderPreview)?OrderPreview:S(d,"order_key"));
        if(const auto* j=WFCatalog::FindContract(route.Job)){
            route.Units=j->Units();
            if(!j->FixedOrigin.IsEmpty())route.From=j->FixedOrigin;
            if(!j->FixedDestination.IsEmpty())route.To=j->FixedDestination;
        }else return;
    }
    const bool loose=route.Job==TEXT("loose"),core=route.Job==TEXT("core");
    const auto* job=WFCatalog::FindContract(route.Job);
    if(!core&&!loose&&!job)return;
    auto nav=SNew(SHorizontalBox);
    auto tab=[&](int j,const FString& label){
        nav->AddSlot().AutoWidth().Padding(0,1,6,2)
            [BenchButton(FString::Printf(TEXT("yard:test:%d"),j),label,[this,j](){
               Lens418=j;Parcel418=0;Rebuild();
             },true,Lens418==j,false,false,EBenchControl::Tab,18)];
    };
    tab(0,TEXT("本单"));tab(1,TEXT("大宗"));tab(2,TEXT("冷链"));
    if(sampling)tab(3,TEXT("采样"));
    tab(4,TEXT("自运"));
    if(!Kept418.Job.IsEmpty())tab(5,TEXT("暂存单"));
    mid->AddSlot().AutoHeight().Padding(0,6,0,6)[nav];
    auto plan=SNew(SHorizontalBox);
    const bool kept=route==Kept418;
    const auto lane=route.From==route.To?WFEconomy::PortName(route.To):
        WFEconomy::PortName(route.From)+TEXT("  →  ")+WFEconomy::PortName(route.To);
    plan->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(lane,20,WFBenchColor::Text)];
    if(loose&&Lens418!=5){
        const int n=route.Units;
        for(const int delta:{-4,4}){
            if(delta>0)plan->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(9,0)
                [WatchLabel(FString::Printf(TEXT("%d U"),n),20,WFBenchColor::Text,true)];
            plan->AddSlot().AutoWidth()[BenchButton(delta<0?TEXT("yard:less"):TEXT("yard:more"),
                delta<0?TEXT("−"):TEXT("+"),[this,n,delta](){Parcel418=FMath::Clamp(n+delta,1,128);Rebuild();},
                delta<0?n>1:n<128,false,false,false,EBenchControl::Tab)];
        }
    }
    plan->AddSlot().AutoWidth().Padding(12,0,0,0)
        [BenchButton(TEXT("yard:keep"),kept?TEXT("移除"):TEXT("暂存"),[this,route,kept](){
            if(kept){Kept418=FRun418{};if(Lens418==5)Lens418=0;}
            else Kept418=route;
            Rebuild();
        },!port.IsEmpty(),false,false,false,EBenchControl::Tab,17)];
    mid->AddSlot().AutoHeight()[plan];
    const FString caption=core?FString(TEXT("岩芯采样")):loose?FString(TEXT("分批自运")):job->Name;
    Topic(side,caption+(core?FString():FString::Printf(TEXT("   %d U"),route.Units)),26);
    const bool busy=g.Cargo.Busy();
    const bool active=!g.Session.FreeFlight();
    for(int index=0;index<2;++index){
        const bool red=index==0;
        const FString id=red?hawk:owl;
        const bool prototype=id.IsEmpty(),own=id==live;
        const FString key=prototype?TEXT("estimate-c03"):id;
        const auto boat=prototype?Make({{"model","snowowl_c03"},{"port",port},{"definition",1}}):M(ships,TCHAR_TO_UTF8(*id));
        // Copy only the dictionaries that will change. The ledger stays shared and read-only.
        auto t=Make(),bank=Make(),book=Clone(fleet);
        t->Values=d->Values;bank->Values=e->Values;
        if(prototype)M(book,"ships")->SetObjectField(key,boat);
        Set(book,"active",key);Set(bank,"fleet",book);Set(t,"economy",bank);
        Set(t,"destination",route.To);
        const int cap=WFEconomy::Capacity(bank);
        const auto condition=own?t:M(boat,"condition");
        const auto wear=Care418(condition);
        const bool same=own||prototype||S(boat,"port")==port;
        const bool noSwitch=!own&&!prototype&&!B(g.Session.VesselQuote(id),"ok");
        FString state,extra;
        const auto tint=red?WFBenchColor::Good:Ink298(TEXT("9AC8F3"));
        bool ok=true;
        int available=cap,need=route.Units;
        if(core){
            const int trays=ZGStrata::count(WFEconomy::Logbook(e));
            available=red?FMath::Max(0,2-trays):0;
            need=1;
            ok=red&&available>0;
            state=!red?TEXT("无样品匣"):!available?TEXT("样品匣已满"):FString::Printf(TEXT("空位 %d / 2"),available);
            if(red)extra=WFEconomy::Equipped(bank,ZGBus::Lab)?TEXT("已装分析仪"):TEXT("支持取样");
        }else if(loose){
            const int trips=(need+cap-1)/cap;
            state=FString::Printf(TEXT("%d 趟"),trips);
            extra=FString::Printf(TEXT("末趟 %d U"),need-(trips-1)*cap);
        }else{
            const auto q=g.Session.OfferFrom418(t,route.Job);
            available=FMath::Max(0,I(q,"free"));
            ok=B(q,"acceptable");
            if(ok)state=prototype?TEXT("建成后可装 1 趟"):own?TEXT("可接   1 趟"):TEXT("换船可接   1 趟");
            else if(!S(q,"selectionReason").IsEmpty())state=Plain418(S(q,"selectionReason"));
            else if(I(q,"shortfall")>0)state=FString::Printf(TEXT("整单缺 %d U"),I(q,"shortfall"));
            else state=Plain418(S(q,"acceptReason"));
            if(job->Cold)extra=FString::Printf(TEXT("故障升温 %.2f °C/s"),WFShipProfile::WarmRate(bank,WFEconomy::Level(bank,TEXT("insulation"))));
            else if(ok&&need<=available)extra=FString::Printf(TEXT("余 %d U"),available-need);
        }
        if((!core||red)&&(noSwitch||busy||active||route.From!=port||(!core&&route.To==port))){
            if(!same)state=WFEconomy::PortName(S(boat,"port"))+TEXT("停泊");
            else if(busy)state=TEXT("等装卸完成");
            else if(active)state=TEXT("有委托在途");
            else if(route.From!=port)state=TEXT("到")+WFEconomy::PortName(route.From)+TEXT("办理");
            else if(route.To==port&&!core)state=TEXT("已在目的地");
            else state=TEXT("暂不能换船");
            ok=false;
        }
        const FString title=(red?FString(TEXT("红隼")):FString(TEXT("雪鸮")))+(own?TEXT("   本船"):prototype?TEXT("   新造"):TEXT(""));
        Ruling(side,5);
        auto line=SNew(SHorizontalBox);
        line->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(title,20,tint)];
        line->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(FString::Printf(TEXT("%d U"),cap),23,WFBenchColor::Text,true)];
        side->AddSlot().AutoHeight().Padding(0,4)[line];
        auto bar=SNew(SHorizontalBox);
        const int scale=core?2:FMath::Max(32,FMath::Max(cap,need));
        auto segment=[&](int amount,FLinearColor color){
            if(amount>0)bar->AddSlot().FillWidth(float(amount)).Padding(0,0,1,0)[GaugeRail(0,8,color)];
        };
        segment(FMath::Min(need,available),tint);
        segment(FMath::Max(0,need-available),loose?Ink298(TEXT("526477")):WFBenchColor::Amber);
        segment(FMath::Max(0,available-need),Ink298(TEXT("3A4A56")));
        segment(scale-FMath::Max(available,need),Ink298(TEXT("1D252E")));
        side->AddSlot().AutoHeight().Padding(0,0,0,6)[bar];
        const bool narrow=state.Len()>9;
        auto verdict=SNew(SHorizontalBox);
        verdict->AddSlot().FillWidth(1)[WatchLabel(state,narrow?16:19,ok?WFBenchColor::Text:WFBenchColor::Amber)];
        if(!extra.IsEmpty()&&!narrow)verdict->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(extra,17,WFBenchColor::Secondary)];
        side->AddSlot().AutoHeight().Padding(0,0,0,4)[verdict];
        if(!wear.IsEmpty())Kicker(side,wear,WFBenchColor::Amber);
    }
}
