"""ZG-DESK-121. Every rock face has one buyer whose notice can be read before the first core: port, raw or refined, thickness, metal, the last
second. The money comes from the two price peaks that nobody could see. Sales that are already in a ledger keep their price.
One section of a header and four sources. No asset, no new save field; the ore book's own rule number goes from 1 to 2 with the first such sale."""

NET = '''inline int net(const Lot& l,int port,int stamp){
    if(l.Units<1||l.Metal<1||port<Belt||port>Foundry)return 0;
    // Mill demand and pit-head bulk collection do not peak together.
    const int phase=(turn(stamp)+port)%5;
    const int grade=l.Metal/l.Units;
    const int freight=port==Foundry?24:port==North?16:0;
    const int raw=24+grade/60+freight+(phase==1?28:0);
    const int concentrate=193+freight+((phase==2||phase==3)?84:0)+(port==Foundry?26:0);
    const int gross=l.Phase==Ore?raw*l.Units:l.Metal*concentrate/10000;
    return int((static_cast<long long>(gross)*l.ShareBP)/10000);
}
'''


def rules(change, unit):
    """The ore section alone. The checks without the game use it too."""
    change('Economy.h',
        (NET, unit('orders121.inl')),
        ('int port,int at,int free,int cash){', 'int port,int at,int free,int cash,int rules=2){'),
        ('minv(9430,b.Grade+4*b.Waste/5):b.Grade;', 'sorted(b):b.Grade;'),
        ('d.Delta=net(l,port,at);', 'd.Delta=net(l,port,at,rules);'))


def install(change, read, unit):
    rules(change, unit)
    change('Economy.cpp',
        ('Set(E,"assay",Make({{"rules",1},', 'Set(E,"assay",Make({{"rules",FMath::Max(1,I(M(E,"assay"),"rules"))},'),
        ('int when,int cash,Map& receipt,bool transfer=false){', 'int when,int cash,Map& receipt,bool transfer=false,int rules=2){'),
        ('if(!operate(l,p,op,site,place(port),when,Capacity(E)-Units(E),cash))return false;',
         'if(!operate(l,p,op,site,place(port),when,Capacity(E)-Units(E),cash,rules))return false;'),
        ('''    write(E,l);
    auto log=Make({{"kind","assay_work"},{"rules",1},''', '''    write(E,l);
    // Only a sale differs between the rules. A reader that does not know the notices takes the save for a newer one.
    const bool noticed=op==ZGAssay::Sell&&rules>1;
    if(noticed)Set(M(E,"assay"),"rules",2);
    auto log=Make({{"kind","assay_work"},{"rules",noticed?2:1},'''),
        ('''        if(!action(E,I(event,"op"),I(event,"site"),I(event,"at"),balance,generated))return false;
''', '''        // Each sale is priced again by the rules it was booked under. They never go back.
        const int rules=I(event,"rules");
        if(rules<1||rules>2||(I(event,"op")==ZGAssay::Sell&&rules<I(M(E,"assay"),"rules"))||
           !action(E,I(event,"op"),I(event,"site"),I(event,"at"),balance,generated,false,rules))return false;
'''))
    change('Catalog.cpp', ('N(M(M(D,"economy"),"assay"),"rules")>1', 'N(M(M(D,"economy"),"assay"),"rules")>2'))
    # The chart: a line below the number of every lane that is thick enough for the notice.
    change('ClientHUD.cpp',
        ('    int Mine=0,Bench=0,Lane=4;\n    UFont* Face=nullptr;\n', '    int Mine=0,Bench=0,Lane=4,Need=0;\n    UFont* Face=nullptr;\n'),
        ('        SLATE_ARGUMENT(int,Lane) SLATE_ARGUMENT(TFunction<void(int)>,Choose)\n    SLATE_END_ARGS()\n    void Construct(const FArguments& a){\n        Face=a._Font;Mine=a._Mine;Bench=a._Bench;Lane=a._Lane;Choose=a._Choose;\n',
         '        SLATE_ARGUMENT(int,Lane) SLATE_ARGUMENT(int,Need) SLATE_ARGUMENT(TFunction<void(int)>,Choose)\n    SLATE_END_ARGS()\n    void Construct(const FArguments& a){\n        Face=a._Font;Mine=a._Mine;Bench=a._Bench;Lane=a._Lane;Need=a._Need;Choose=a._Choose;\n'),
        ('        float roof[7],thickness[7],echo[7];\n', '        float roof[7],thickness[7],echo[7];\n        bool enough[7];\n'),
        ('            echo[i]=ZGAssay::response(b)*.01f;\n        }\n', '            echo[i]=ZGAssay::response(b)*.01f;\n            enough[i]=Need>0&&b.Units>=Need;\n        }\n'),
        ('            line({P(i*dx,0),P(i*dx,h)},Ink(.03f,.12f,.14f,.55f),1.f);\n',
         '            line({P(i*dx,0),P(i*dx,h)},Ink(.03f,.12f,.14f,.55f),1.f);\n            if(enough[i])box(P(x-13,size.Y-4),P(26,2.f),mint,4);\n'),
        ('type,ESlateDrawEffect::None,active?hot:gray);\n        }\n        return base+5;', 'type,ESlateDrawEffect::None,active?hot:enough[i]?mint:gray);\n        }\n        return base+5;'))
    # ... and the page is laid out again in the second in which its notice gets out of reach.
    change('ClientHUD.cpp',
        ('        auto Key=StructureKey();\n        if(Key!=LastStructure)BuildTree(MoveTemp(Key));\n',
         '        auto Key=StructureKey();\n        if(Key!=LastStructure||Passed121())BuildTree(MoveTemp(Key));\n'))
    change('Workbench298.inl',
        # a quote keeps the lot it is for
        ('// rights and integer sale as a raw delivery at this shift\'s pit-head price.\n', '// rights and integer sale as a raw delivery at the pit-head price.\n'),
        ('    int Discarded=0;\n    bool Room=false,CanOrder=false;\n    static FDrillBid347 Quote(', '    int Discarded=0;\n    bool Room=false,CanOrder=false;\n    ZGAssay::Lot Aboard;\n    static FDrillBid347 Quote('),
        ('        q.Sale=ZGAssay::net(sample,port,now);\n', '        q.Aboard=sample;\n        q.Sale=ZGAssay::net(sample,port,now);\n'),
        # nothing changes with the shift any more
        ('// Only the selling shift moves while the offer stays open. No assumed trip.\n', '// Only the buyer\'s last second can pass while the offer stays open. No assumed trip.\n'),
        ('''    bool NextShift(int start)const{
        return ZGAssay::turn(start)!=ZGAssay::turn(start+Wait);
    }
''', ''),
        ('\nvoid Prospect298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){\n', '\n' + unit('orders121_page.inl') + '\nvoid Prospect298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){\n'),
        # before the core
        ('''        Right->AddSlot().AutoHeight().Padding(0,9)[SNew(SWayfarerVein).Font(Font).Mine(rock).Bench(face).Lane(trace).Choose(choose)];
''', '''        const auto buyer=Buyer121(rock,face,Aboard121(rock,face,trace,c.waiting()?FMath::Max(0,c.Ready-at):b.Drill,at));
        const bool reach=buyer.Near(at);
        Notice121(Right,buyer,reach);
        Right->AddSlot().AutoHeight().Padding(0,9)[SNew(SWayfarerVein).Font(Font).Mine(rock).Bench(face).Lane(trace).Need(reach?buyer.Ask.Units:0).Choose(choose)];
'''),
        ('Row298(Right,TEXT("矿层厚度"),FString::Printf(TEXT("%.2f m"),SA::width(b)*.01),WFBenchColor::Text,true);',
         'Row298(Right,TEXT("矿层厚度  /  可采"),FString::Printf(TEXT("%.2f m  /  %d U"),SA::width(b)*.01,b.Units),WFBenchColor::Text,true);'),
        # the cut
        ('''        auto labels=SNew(SHorizontalBox);
        labels->AddSlot().FillWidth(1)[WatchLabel(TEXT("方案   /   自留   /   垫付"),17,WFBenchColor::Secondary)];
        labels->AddSlot().AutoWidth()[WatchLabel(TEXT("本班预估净得"),17,WFBenchColor::Secondary)];
''', '''        const auto buyer=Buyer121(l.Rock,l.Lease,split.Seconds+Cart121);
        const bool reach=buyer.Near(at);
        const FString gap=Gap121(split.Aboard,buyer.Ask);
        // The buyer's port gets a column of its own when this cut is taken there, raw sale at the face included in the first one.
        const bool sold=reach&&gap.IsEmpty()&&(buyer.Port!=port||buyer.Ask.Refined);
        if(reach)Taken121(Right,buyer,gap);
        auto last=[&](TSharedRef<SHorizontalBox> row,TSharedRef<SWidget> cell){row->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(126).HAlign(HAlign_Right)[cell]];};
        auto labels=SNew(SHorizontalBox);
        labels->AddSlot().FillWidth(1)[WatchLabel(TEXT("方案   /   自留   /   垫付"),17,WFBenchColor::Secondary)];
        labels->AddSlot().AutoWidth()[WatchLabel(TEXT("砾环净得"),17,WFBenchColor::Secondary)];
        if(sold)last(labels,WatchLabel(buyer.Port==port?FString(TEXT("精炼净得")):buyer.Brief+TEXT("净得"),17,WFBenchColor::Secondary));
'''),
        ('''            Right->AddSlot().AutoHeight().Padding(0,5,0,2)[DataRow(terms,CR298(bid.Net),ink,true)];
''', '''            auto figures=SNew(SHorizontalBox);
            figures->AddSlot().FillWidth(1).VAlign(VAlign_Center)[DataRow(terms,CR298(bid.Net),sold?WFBenchColor::Secondary:ink,true)];
            if(sold)last(figures,SNew(STextBlock).Text(T(CR298(Filled121(bid.Aboard,buyer,at)))).Font(FigureFace(26,24)).ColorAndOpacity(ink));
            Right->AddSlot().AutoHeight().Padding(0,5,0,2)[figures];
'''),
        # on board
        ('''        Line(Right,TEXT("无分选线"),24);
''', '''        Line(Right,TEXT("无分选线"),24);
        if(Due121(Right,l,at)==TEXT("belt_mine"))route(TEXT("belt_mine"),TEXT("砾环采掘点"));
'''),
        ('''    Row298(Right,TEXT("现卖净得"),CR298(SA::net(l,place,at)-l.Cost),WFBenchColor::Text,true);
''', '''    Row298(Right,TEXT("现卖净得"),CR298(SA::net(l,place,at)-l.Cost),WFBenchColor::Text,true);
    const FString buyer=Due121(Right,l,at);
'''),
        ('''            head->AddSlot().FillWidth(1)[WatchLabel(TEXT("完工即售 · 预计净得"),18,WFBenchColor::Secondary)];
            head->AddSlot().AutoWidth()[Dynamic([this](){
                const int now=WFEconomy::ProspectTime(Runtime->Game->Session.Data());
                return FString::Printf(TEXT("%d 秒换班"),SA::Period-now%SA::Period);
            },17)];
''', '''            head->AddSlot().FillWidth(1)[WatchLabel(TEXT("精炼后现卖净得"),18,WFBenchColor::Secondary)];
'''),
        ('''                row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,8,0)[Dynamic([this,quote](){
                    const int now=WFEconomy::ProspectTime(Runtime->Game->Session.Data());
                    return quote.NextShift(now)?FString(TEXT("跨班")):FString();
                },16)];
''', ''),
        ('''            else route(TEXT("haven"),TEXT("启明港"));
        }
    }
    action(SA::Sell,''', '''            else if(buyer!=TEXT("haven"))route(TEXT("haven"),TEXT("启明港"));
        }
    }
    if(!buyer.IsEmpty())route(buyer,WFEconomy::PortName(buyer));
    action(SA::Sell,'''))
