"""T0026: braking, a page and the menu stop the ship, not the clock of a promised load. The pilot now sees what is left of it
wherever the ship stands still, and is told when a place in a line was given up. Read-outs only: nothing new is saved or sent,
and fees, queues and the server stay as they are."""


def install(change,read,unit):
    change("GameRuntime.cpp",
        ('if(Joining){Set(Body,"fixRev",1);','if(Joining){Set(Body,"dueRev",1);Set(Body,"fixRev",1);'),
        ('        Link->Sector=Link->Quay&&I(Data,"sector")==1;\n',
         '        Link->Sector=Link->Quay&&I(Data,"sector")==1;\n        if(Link->Sector&&Has(Data,"dueClock"))Restore114(M(Data,"dueClock"));\n'),
        ('    double LoadAt=0.,TurnEnd=0.;\n',
         '    double LoadAt=0.,TurnEnd=0.;\n    FString HoldJob114,HoldPort114;\n    double HoldEnd114=0.;\n    bool ExitLost114=false;\n'),
        ('static void QuayRead(const Map& Data){\n',unit("clock114_lane.inl")+'static void QuayRead(const Map& Data){\n'),
        ('        Board->RemoveField(TEXT("remaining"));\n','        Board->RemoveField(TEXT("remaining"));\n        Hold114(Board);\n'),
        # A page or the menu ends the request for the door. Until now nobody said so.
        ('    auto& E=Link->Exit;\n    if(E.Id&&!Matches280(G))CancelHaven280();\n    if(Link->SentDock==TEXT("haven")){',
         '    auto& E=Link->Exit;\n    if(E.Id&&!Matches280(G))Link->ExitLost114=CancelHaven280();\n    if(Link->SentDock==TEXT("haven")){'),
        ('bool PollHaven280(FWayfarerGameplay& G,bool Held){\n','bool PollHaven280(FWayfarerGameplay& G,bool Held){\n    Return114(G);\n'),
        ('            if(Link->Stopped||Link->PrivateOffline||Link->Session.IsEmpty())CancelHaven280();\n',
         '            if((Link->Stopped||Link->PrivateOffline||Link->Session.IsEmpty())&&CancelHaven280())Link->ExitLost114=true;\n'),
        # Braking in the line for Haven gives the place back. The port's own answer says whether it did.
        ('    if(Link->Protocol281){\n        Link->Home281=M(Data,"havenReturn");\n',
         '    if(Link->Protocol281){\n'
         '        const bool Queued114=In(S(Link->Home281,"phase"),{"holding","joining"});\n'
         '        Link->Home281=M(Data,"havenReturn");\n'
         '        if(Queued114&&Owner->Game&&S(Link->Home281,"phase")==TEXT("filed")&&!Owner->Game->Flight.Cruise&&!Owner->Game->Flight.Docking)\n'
         '            Owner->Game->Message=TEXT("已退出进港排队");\n'))
    # The brake spoke of a running cold chain over any load, and over an empty hold.
    change("Gameplay.cpp",
        ('Message=TEXT("正在减速，冷链继续运行；按 C 返回航路。");return;}',
         'Message=WFCold::HasCargo(Session.Data())?TEXT("减速中 · 冷链运行中 · C 复航"):TEXT("减速中 · C 复航");return;}'))
    change("ClientHUD.cpp",
        ('int32 ExitTicket287();\n','int32 ExitTicket287();bool HoldLeft114(FString&,int32&);bool Silent114();\n'),
        ('FText T(const FString& Text){return FText::FromString(WFKeys329::Display(Text));}\n',
         'FText T(const FString& Text){return FText::FromString(WFKeys329::Display(Text));}\n'+unit("clock114_rule.inl")),
        ('    WFFlightGuidance::FSnapshot FlightUI;\n','    WFFlightGuidance::FSnapshot FlightUI;\n    WFDue114::FClock Due114;\n'),
        ('        FlightUI=WFFlightGuidance::Read(G,UI,RepairUI);\n','        FlightUI=WFFlightGuidance::Read(G,UI,RepairUI);\n        WFDue114::Read(Due114,G,UI);\n'),
        ('Status->AddSlot().AutoHeight().Padding(0,6,0,0)[Next];\n',
         'Status->AddSlot().AutoHeight().Padding(0,6,0,0)[Next];\n        Status->AddSlot().AutoHeight().Padding(0,6,0,0)[Clock114(false)];\n'),
        ('                [WatchLabel(Shore?TEXT("泊位导览"):TEXT("舱内导览"),19,WFBenchColor::Secondary)];\n',
         '                [WatchLabel(Shore?TEXT("泊位导览"):TEXT("舱内导览"),19,WFBenchColor::Secondary)];\n'
         '            Bar->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,36,0)[Clock114(true)];\n'),
        ('            Bar->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(TEXT("航行日志"),31,WFBenchColor::Text)];\n',
         '            Bar->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(TEXT("航行日志"),31,WFBenchColor::Text)];\n'
         '            Bar->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,36,0)[Clock114(true)];\n'),
        ('                Body->AddSlot().AutoHeight().Padding(0,7,0,11)[WatchLabel(TEXT("逐光"),34,WFBenchColor::Text)];\n',
         '                Body->AddSlot().AutoHeight().Padding(0,7,0,11)[WatchLabel(TEXT("逐光"),34,WFBenchColor::Text)];\n'
         '                if(G.Started)Body->AddSlot().AutoHeight()[Clock114(true)];\n'))
    change("Workbench298.inl",
        ('void Deadline60(TSharedRef<SVerticalBox> root60,const FString& name60,int steps60){\n',
         unit("clock114_face.inl")+'void Deadline60(TSharedRef<SVerticalBox> root60,const FString& name60,int steps60){\n'),
        ('            Kicker(side,Has(record,"depot")?TEXT("在「共享星域」更新星域码"):TEXT("房主已重开？在「双机联营」换码"),WFBenchColor::Secondary);\n',
         '            Kicker(side,Has(record,"depot")?TEXT("在「共享星域」更新星域码"):TEXT("房主已重开？在「双机联营」换码"),WFBenchColor::Secondary);\n'
         '        side->AddSlot().AutoHeight().Padding(0,7)[Clock114(true)];\n'),
        ('                [NavEdge(Tips373,WFBenchColor::ELeaf::Strip,FMargin(6,6))];\n        }\n',
         '                [NavEdge(Tips373,WFBenchColor::ELeaf::Strip,FMargin(6,6))];\n        }\n'
         '        if(!UI.Docked)PortActions374->AddSlot().AutoHeight().HAlign(HAlign_Right).Padding(0,8,0,0)[Clock114(false,true)];\n'))

def finish425(change):
    """Keep the outcome on its own readout. Arrival guidance may replace G.Message in the same tick."""
    change("GameRuntime.cpp",
        ("    double HoldEnd114=0.;", "    double HoldEnd114=0.,ReceiptUntil425=0.;"),
        ("    if(Left<1){Link->HoldJob114.Empty();return;}",
         "    Link->ReceiptUntil425=0.;\n    if(Left<1){Link->HoldJob114.Empty();return;}"),
        ('Restore114(M(Data,"dueClock"));',
         'Restore114(Has(Data,"dueEnded")?M(Data,"dueEnded"):M(Data,"dueClock"));'),
        ("if(Job.IsEmpty()||Seconds<1||", "if(Job.IsEmpty()||Seconds<0||"),
        ("    const double End=FPlatformTime::Seconds()+Seconds;",
         "    if(Seconds>0||Link->HoldJob114!=Job)Link->ReceiptUntil425=0.;\n    const double End=FPlatformTime::Seconds()+Seconds;"),
        ("    Seconds=FMath::CeilToInt(Link->HoldEnd114-FPlatformTime::Seconds());\n    return Seconds>0;",
         """    const double Now=FPlatformTime::Seconds();
    Seconds=FMath::Max(0,FMath::CeilToInt(Link->HoldEnd114-Now));
    if(Seconds>0)return true;
    if(Link->ReceiptUntil425==0.){
        if(!FreshQuay())return true;
        Link->ReceiptUntil425=Now+9.;
    }
    return Now<Link->ReceiptUntil425;"""),
        ("""    const bool Late=Carried114()&&FreshQuay()&&FPlatformTime::Seconds()>Link->HoldEnd114+2.;
    if(Late){
        G.Message=(Link->HoldPort114==TEXT("haven")?TEXT("启明"):TEXT("石脊"))+FString(TEXT("留位已过，运费不变"));
        Link->HoldJob114.Empty();
    }else if(Link->ExitLost114)G.Message=TEXT("已取消离港");""",
         '    if(Link->ExitLost114)G.Message=TEXT("已取消离港");'))
    change("ClientHUD.cpp",
        ("    bool Shown=false,Frozen=false;", "    bool Shown=false,Frozen=false,Notice=false,Checking=false;"),
        ('    FString Figure()const{return FString::Printf(TEXT("%d:%02d"),Left/60,Left%60);}',
         """    FString Figure()const{
        if(Notice)return Checking?TEXT("待核对"):TEXT("运费不变");
        return FString::Printf(TEXT("%d:%02d"),Left/60,Left%60);
    }"""),
        ('    if(WFLane::HoldLeft114(Port,Out.Left))Out.Name=Port==TEXT("haven")?TEXT("启明留位"):TEXT("石脊留位");',
         """    Out.Notice=false;Out.Checking=false;
    if(WFLane::HoldLeft114(Port,Out.Left)){
        Out.Name=Port==TEXT("haven")?TEXT("启明留位"):TEXT("石脊留位");
        if(!Out.Left){
            Out.Notice=true;Out.Checking=WFLane::Silent114();
            if(!Out.Checking)Out.Name+=TEXT("已过");
            Out.Shown=!UI.Docked;
            return;
        }
    }"""))
    change("Workbench298.inl",
        ("return T(Held?Due114.Name+", "return T(Held&&!Due114.Notice?Due114.Name+"),
        ("return Due114.Left>0&&(Held||Due114.Shown)?", "return (Due114.Left>0||Due114.Notice)&&(Held||Due114.Shown)?"))
