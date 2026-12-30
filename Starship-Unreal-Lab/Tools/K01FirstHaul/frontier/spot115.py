"""T0039: the income of a load that is bought to be sold elsewhere is shown as a range for the whole load, dated with the shift that it goes by.
The pay of a signed order is one figure and says so. Ports without a bulletin no longer show their live shelves. Read-outs only:
prices, trades, bills and the save stay as they are."""


def install(change,read,unit):
    change("Economy.cpp",
        ("static Map ReceivingWire408(", "namespace Wants105 {static bool heard(const Map&,const FString&,ZGRegion::State&);}\nstatic Map ReceivingWire408("),
        ("    const auto receipt=Clone(wire);\n    const auto x=District::snapshot(E);",
         "    const auto receipt=Clone(wire);\n    // The rescue report is public. Replay it from the previous bulletin and\n    // the receipt, so an unrelated sale after unloading cannot leak into it.\n    ZGRegion::State x;\n    if(!Wants105::heard(E,Dispatch::location(E),x))return wire;"),
        ("static Map DistrictProjection(const Map& E,const FString& port){\n",
         unit("spot115_shelf.inl")+"static Map DistrictProjection(const Map& E,const FString& port){\n"),
        ('    Set(book,"low",Clone(M(wire,"low")));\n    return p;\n',
         '    Set(book,"low",Clone(M(wire,"low")));\n    Far115::publish(E,p,port);\n    return p;\n'),
        ("Map Quote(const Map& D,const FString& Good,int32 Qty,bool Buying)\n{\n",
         unit("spot115_rule.inl")+"Map Quote(const Map& D,const FString& Good,int32 Qty,bool Buying)\n{\n"))
    change("ClientHUD.cpp",
        ('#include "WayfarerEntry.h"\nnamespace WFLane{\n',
         '#include "WayfarerEntry.h"\nnamespace WFEconomy{WFData::Map Span115(const WFData::Map&,const FString&,const FString&,int,double);}\nnamespace WFLane{\n'),
        ('        MarketColumns(Table,TEXT("港口"),Selling?TEXT("预估 / CR"):TEXT("报价 / CR"),TEXT("损益 / CR"));\n',
         '        MarketColumns(Table,TEXT("港口"),Selling?TEXT("预估 / CR"):TEXT("报价 / CR"),TEXT("损益 / CR"));\n'
         '        Map Heard;\n'),
        ('        if(!CostShown)Line(Table,FString::Printf(TEXT("成本 %d CR"),I(Comparison,"cost")),15);\n',
         '        if(Heard)Line(Table,Heard115(Heard),15);\n'
         '        if(!CostShown)Line(Table,FString::Printf(TEXT("成本 %d CR"),I(Comparison,"cost")),15);\n'),
        ('            const TCHAR* Prefix=Here?TEXT(""):TEXT("约 ");\n',
         '            if(const auto Span=WFEconomy::Span115(M(D,"economy"),S(Row,"port"),TEXT("parts"),Qty,100.)){\n'
         '                if(!Heard||I(Span,"asof")<I(Heard,"asof"))Heard=Span;\n'
         '                const int Low=I(Span,"low"),High=I(Span,"high"),Paid=I(Row,"cost");\n'
         '                MarketColumns(Table,S(Row,"name"),FString::Printf(TEXT("%d–%d"),Low,High),FString::Printf(TEXT("%+d 至 %+d"),Low-Paid,High-Paid));\n'
         '                continue;\n'
         '            }\n'
         '            const TCHAR* Prefix=Here?TEXT(""):TEXT("约 ");\n'))
    change("Workbench298.inl",
        ("void Parcel248(TSharedRef<SVerticalBox> pane,const FString& here,const FString& there,const FString& good,int n,\n    int total,bool forecast,int difference,bool purchasing){\n",
         unit("spot115_face.inl")+
         "void Parcel248(TSharedRef<SVerticalBox> pane,const FString& here,const FString& there,const FString& good,int n,\n    int total,bool forecast,int difference,bool purchasing,const Map& span=Map()){\n"),
        ("    if(bid){\n        const FString dest=",
         "    const int low=span?I(span,\"low\")-total:difference,high=span?I(span,\"high\")-total:difference;\n    if(bid){\n        const FString dest="),
        ('            pane->AddSlot().AutoHeight().Padding(0,0,0,6)[WatchLabel(dest,19,WFBenchColor::Text)];\n'
         '            Row298(pane,TEXT("预估差价"),GroupCR(difference,true)+TEXT(" CR"),\n'
         '                difference<0?WFBenchColor::Loss:difference?WFBenchColor::Good:WFBenchColor::Secondary,true);\n',
         '            auto way=SNew(SHorizontalBox)+SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(dest,19,WFBenchColor::Text)];\n'
         '            if(span)way->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Heard115(span),16,WFBenchColor::Secondary)];\n'
         '            pane->AddSlot().AutoHeight().Padding(0,0,0,6)[way];\n'
         '            Swing115(pane,TEXT("预估差价"),low,high);\n'
         '            if(span)Room115(pane,span,n);\n'),
        ('            [Light247(dest,21,WFBenchColor::Text,430)];\n',
         '            [SNew(SVerticalBox)+SVerticalBox::Slot().AutoHeight()[Light247(dest,21,WFBenchColor::Text,430)]\n'
         '                +SVerticalBox::Slot().AutoHeight().Padding(0,span?5.f:0.f,0,0)[WatchLabel(span?Heard115(span)+TEXT(" · 两班内估价"):FString(),span?16:1,WFBenchColor::Text)]];\n'),
        ('        const auto expected=FString::Printf(TEXT("%.2f CR/U"),(double(total)+difference)/n);\n'
         '        Row298(pane,TEXT("估售均价"),expected);\n',
         '        const auto each=[&](int margin){return FString::Printf(TEXT("%.2f"),(double(total)+margin)/n);};\n'
         '        Range115(pane,TEXT("估售均价"),each(low),each(high),TEXT("CR/U"),WFBenchColor::Text);\n'),
        ('    if(bid)Row298(pane,TEXT("预估差价"),GroupCR(difference,true)+TEXT(" CR"),\n'
         '        difference<0?WFBenchColor::Loss:difference?WFBenchColor::Good:WFBenchColor::Secondary,true);\n'
         '    Ruling(pane,9);\n',
         '    if(bid)Swing115(pane,TEXT("预估差价"),low,high);\n'
         '    if(bid&&span)Room115(pane,span,n);\n'
         '    Ruling(pane,9);\n'),
        ('        if(article)Parcel248(Details,G.Session.Dock(),WFEconomy::Destination(D),Good,Trade.Quantity,Trade.Total.GetValue(),\n'
         '                estimate,estimate?Trade.Profit.GetValue():0,Trade.Buying);\n',
         '        const auto Span=estimate?WFEconomy::Span115(E,WFEconomy::Destination(D),Good,Trade.Quantity,\n'
         '            Has(Quote,"forecastQuality")?N(Quote,"forecastQuality"):100.):Map();\n'
         '        if(article)Parcel248(Details,G.Session.Dock(),WFEconomy::Destination(D),Good,Trade.Quantity,Trade.Total.GetValue(),\n'
         '                estimate,estimate?Trade.Profit.GetValue():0,Trade.Buying,Span);\n'),
        ('                    if(Folio==TEXT("unit"))Row298(Details,TEXT("买入 / 估售"),\n'
         '                        FString::Printf(TEXT("%.2f / %.2f CR/U"),Paid/Trade.Quantity,Back/Trade.Quantity),WFBenchColor::Text,true);\n',
         '                    if(Folio==TEXT("unit")){\n'
         '                        const auto Each=[&](double Sum){return FString::Printf(TEXT("%.2f"),Sum/Trade.Quantity);};\n'
         '                        Range115(Details,TEXT("买入均价"),Each(Paid),Each(Paid),TEXT("CR/U"),WFBenchColor::Text);\n'
         '                        Range115(Details,TEXT("估售均价"),Each(Span?I(Span,"low"):Back),Each(Span?I(Span,"high"):Back),TEXT("CR/U"),WFBenchColor::Text);\n'
         '                    }\n'),
        ('                            const auto projected=WFEconomy::ProjectedMarket(E,there);\n'
         '                            if(WFEconomy::DistrictRoom(projected,there,Good)>=qty){\n',
         '                            const double grade=Good==TEXT("medicine")?N(M(Hold,"medicine"),"quality"):100.;\n'
         '                            const auto projected=WFEconomy::ProjectedMarket(E,there);\n'
         '                            if(const auto far=WFEconomy::Span115(E,there,Good,qty,grade);far&&WFEconomy::DistrictRoom(projected,there,Good)>=qty){\n'
         '                                Swing115(Details,WFEconomy::PortName(there)+TEXT(" · 预估差价"),I(far,"low")-I(bid,"cost"),I(far,"high")-I(bid,"cost"));\n'
         '                                Details->AddSlot().AutoHeight().HAlign(HAlign_Right)[WatchLabel(Heard115(far),16,WFBenchColor::Secondary)];\n'
         '                                Room115(Details,far,qty);\n'
         '                            }else if(WFEconomy::DistrictRoom(projected,there,Good)>=qty){\n'),
        ('B(Q,"acceptable")?TEXT("净收入"):TEXT("可接后净收")','B(Q,"acceptable")?TEXT("签约净收入"):TEXT("可接后净收")'),
        ('Supply->Values.IsEmpty()?TEXT("预计净收入"):TEXT("本批净收")','Supply->Values.IsEmpty()?TEXT("签约净收入"):TEXT("本批净收")'),
        ('                Row298(Detail,label,CR298(I(extra,"price")*I(extra,"units")),WFBenchColor::Good);\n            }\n',
         '                Row298(Detail,label,CR298(I(extra,"price")*I(extra,"units")),WFBenchColor::Good);\n            }\n'
         '            if(IssuedSlip&&!B(Q,"settled"))OwnLoad115(Detail,E,S(Q,"destination"));\n'),
        ('            [WatchLabel(FString::Printf(TEXT("预计差价   +%d CR"),I(Price,"profit")),18,WFBenchColor::Good)];\n',
         '            [WatchLabel(TEXT("预估差价   ")+GroupCR(Low,true)+(Low==High?FString():TEXT(" 至 ")+GroupCR(High,true))+TEXT(" CR"),18,High<0?WFBenchColor::Loss:Low<0?WFBenchColor::Amber:WFBenchColor::Good)];\n'
         '        if(Span)Link->AddSlot().AutoWidth().Padding(0,0,18,0).VAlign(VAlign_Center)[WatchLabel(Heard115(Span),16,WFBenchColor::Secondary)];\n'),
        ('    if(!B(Price,"ok")||I(Price,"profit")<=0||I(Price,"total")<=0)return;\n',
         '    if(!B(Price,"ok")||I(Price,"profit")<=0||I(Price,"total")<=0)return;\n'
         '    const auto Span=WFEconomy::Span115(M(StateNow,"economy"),TEXT("haven"),TEXT("ore"),4,100.);\n'
         '    const int Low=Span?I(Span,"low")-I(Price,"total"):I(Price,"profit"),High=Span?I(Span,"high")-I(Price,"total"):Low;\n'),
        ('        note355(jump355?TEXT("仅计跃迁段 · 估价随行情变动"):TEXT("按到港行情估算 · 非锁价"),tint355);\n',
         '        note355(jump355?FString(TEXT("仅计跃迁段 · 估价随行情变动")):lot355.Ahead&&Has(lot355.Ahead,"district")?\n'
         '            TEXT("按")+Heard115(Make({{"asof",I(M(lot355.Ahead,"district"),"shift")}}))+TEXT("估算，到港重新报价"):FString(TEXT("按到港行情估算 · 非锁价")),tint355);\n'))
