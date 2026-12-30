"""A read-only projection of the reconciled ledger / an on-demand, local quay page."""
def install(change,read,unit):
    opening='namespace ZGHistory363 {'
    shared=unit('arrivals434.h')+unit('arrivals434.inl')+opening
    for target in ('ClientHUD.cpp','Economy.cpp'):
        change(target,(opening,shared),('struct Archive {','struct Archive {\n    ZGIntake434::Journal Intake;'))
    shift='static bool shift(const Map& E,int requested,ZGHistory363::Archive* trail363=nullptr,int line363=0){'
    step='if(!ZGRegion::advance(x,requested,a))return false;'
    company='const auto book363=Partner::read(E);'
    feeder='Dispatch::turn(E,requested/3-1,true,missing-Remaining(E),true);'
    port='''if(!Contains(Paid,S(Entry,"id"))||!Dispatch::receive(Replay,S(Entry,"id"),I(Entry,"to"))||
               !Equal(Item,A(Replay,"ledger").Last()))return false;'''
    market='if(!Counter::receive(Replay,I(Entry,"to"))||!Equal(Item,A(Replay,"ledger").Last()))return false;'
    instant='if(!signedAtDock||Buying)NurseryTrade(Replay,Stock,Port,Good,Qty,Buying);'
    change('Economy.cpp',
           (shift,unit('intake434.inl')+shift),
           ('ZGHistory363::Archive fresh363;','ZGHistory363::Archive fresh363;\n    fresh363.Intake.Open=out363.Intake.Open;'),
           (step,'''const bool logging434=trail363&&trail363->Intake.Open;
    const auto start434=x;
    '''+step+'''
    if(logging434)ZGIntake434::landings(start434,a,[&](int i,int slot,int prior,int n){
        arrival434(trail363->Intake,ZGIntake434::Shuttle,slot,FString::Printf(TEXT("B%d-%d"),requested,i+1),
                   requested,line363,prior,n);
    });
    const auto landed434=x;'''),
           (company,company+'''
        if(logging434&&book363.Active&&book363.Delivered==requested&&book363.Freight>0){
            const int slot434=ZGRegion::Roads[book363.Source].To;
            arrival434(trail363->Intake,ZGIntake434::Company,slot434,FString::Printf(TEXT("Q%d"),book363.Depart),
                       requested,line363,landed434.Qty[slot434],book363.Freight);
        }'''),
           (feeder,'''const int aid434=missing-Remaining(E);
        const int shelf434=logging434?I(Dispatch::farm(E),"parts"):0;
        '''+feeder+'''
        if(logging434){
            const int food434=I(Dispatch::watch(E),"shuttle");
            if(food434>0)trail363->Intake.add(ZGIntake434::Shuttle,TEXT("relay"),TEXT("watch"),
                FString::Printf(TEXT("Z%d"),requested),requested,line363,0,food434,service434(E)-food434,service434(E));
            if(aid434>0)trail363->Intake.add(ZGIntake434::Shuttle,TEXT("meadow"),TEXT("parts"),
                FString::Printf(TEXT("W%d"),requested),requested,line363,0,aid434,shelf434,
                shelf434+Dispatch::span(8-aid434,8,6,8));
        }'''),
           ('return !carried||land(E,M(item,"rescue"));','''if(!carried)return true;
    const auto parcel434=M(item,"rescue");
    if(!land(E,parcel434))return false;
    if(trail363&&trail363->Intake.Open){
        for(int slot434:{int(ZGRegion::MineParts),int(ZGRegion::MineFood)}){
            const int qty434=I(parcel434,Good[slot434]);
            if(qty434)arrival434(trail363->Intake,ZGIntake434::Shuttle,slot434,FString::Printf(TEXT("Y%d"),t),
                t,line363,I(rack(E,slot434),Id[slot434])-qty434,qty434);
        }
    }
    return true;'''),
           (port,port+'''
            if(trail363&&trail363->Intake.Open)District::personal434(trail363->Intake,Replay,Entry,row+1);'''),
           (market,'''const bool sale434=trail363&&trail363->Intake.Open;
            const int prior434=sale434&&S(Entry,"port")==TEXT("meadow")&&S(Entry,"good")==TEXT("parts")?
                I(Dispatch::farm(Replay),"parts"):-1;
            '''+market+'''
            if(sale434)District::personal434(trail363->Intake,Replay,Entry,row+1,prior434);'''),
           (instant,'''const bool booked434=trail363&&trail363->Intake.Open&&!Buying&&!signedAtDock;
            const int shelf434=booked434&&Port==TEXT("meadow")&&Good==TEXT("parts")?Count(Stock,Good)-Qty:-1;
            '''+instant+'''
            if(booked434){
                auto receipt434=Make({{"kind","trade_rack"},{"port",Port},{"good",Good},{"from",0},{"to",Qty},{"shipment",-(row+1)}});
                District::personal434(trail363->Intake,Replay,receipt434,row+1,shelf434);
            }'''))

    # Page fields travel only with interested board reads. Sending no fields
    # or talking to an older host keeps the original market fully operational.
    change('ClientHUD.cpp',('WFData::Map QuayBoard();','WFData::Map QuayBoard();\n    void Intake434(int,bool);'))
    change('GameRuntime.cpp',
           ('int32 QuayRev=2,RackCount=0;','int32 QuayRev=2,RackCount=0,Before434=-1;\n    bool Mine434=false;'),
           ('int QuayVersion(bool interested){','''void Intake434(int cursor,bool own){
    if(!HasQuay()||(Link->Before434==cursor&&Link->Mine434==own))return;
    Link->Before434=cursor;Link->Mine434=own;Link->ReadAt=0.;
}
int QuayVersion(bool interested){'''),
           ('''        Set(Body,"board",true);
        const auto duty''','''        Set(Body,"board",true);
        if(Link->Before434>=0&&Now<Link->ReadUntil&&Link->SentDock==Link->ConfirmedDock)
            Set(Body,"arrivals",Make({{"before",Link->Before434},{"mine",Link->Mine434}}));
        const auto duty'''))
    ledger='    void Ledger298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){'
    change('Workbench298.inl',
           (ledger,unit('arrivals_panel434.inl')+ledger+'''
        if(Folio==TEXT("book434")){
            IntakeView434(Mid,Right,false,Runtime->Game->Session.Data());return;
        }'''),
           ('        LedgerHistory(Right);','        IntakeLink434(Mid,false);\n        LedgerHistory(Right);'),
           ('    void DockPage(const FString& Id){','''    void DockPage(const FString& Id){
        if(Id!=DockSection&&Folio==TEXT("joint434"))WFLane::Intake434(-1,false);'''),
           ('    auto good=[](const FString& key){return key==TEXT("parts")?FString(TEXT("备件")):FString(TEXT("矿料"));};',
            '''    if(Folio==TEXT("joint434")&&B(Board,"arrivalLog")){IntakeView434(sheet,side,true,Board);return;}
    auto good=[](const FString& key){return key==TEXT("parts")?FString(TEXT("备件")):FString(TEXT("矿料"));};'''),
           ('    if(!QuaySheet && buying && (I(Board,"missing")||I(Board,"receipt"))){',
            '''    if(!QuaySheet&&B(Board,"arrivalLog"))IntakeLink434(side,true);
    if(!QuaySheet && buying && (I(Board,"missing")||I(Board,"receipt"))){'''))
