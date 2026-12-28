"""T0071. A pier estimate is a hint, not a grant. Keep old peers operational."""
def install(change,read,unit):
    home='static void ReportHome281(const FWayfarerGameplay& G,const Map& Body,double Now){'
    mark='Link->HomeSent281=Now;'
    flight='Label=Ahead>0?FString::Printf(TEXT("进港 · 前方 %d 艘"),Ahead):FString(TEXT("等待进港许可"));'
    change('GameRuntime.cpp',
        ('bool Piers297=false;', 'bool Piers297=false,Plan373=false,Asked373=false;\n    int32 Ask373=0;\n    double Since373=-30.;\n    Map Meter373;'),
        ('int32 Serial=0,Id=0,Queue=-1;', 'int32 Serial=0,Id=0,Queue=-1;\n        FString Delay373;'),
        (home,unit('pier373.inl').strip()+'\n'+home),
        (mark,mark+'''
    Link->Asked373=false;
    if(Link->Ask373){
        if(Link->Plan373&&BeforeClimb373(G)&&M(Body,"pose")){
            Set(Body,"divertPier",Link->Ask373);
            Link->Asked373=true;
        }else Link->Ask373=0;
    }'''),
        ('Set(Body,"pierRev",1);','Set(Body,"pierRev",1);Set(Body,"planRev",1);'),
        ('(Link->SawSession&&Link->Home297!=NewBay)', '''(Link->SawSession&&Link->Home297!=NewBay&&
                !(HasSills&&I(Data,"planRev")==1&&Owner->Game&&BeforeClimb373(*Owner->Game)&&
                  S(M(Data,"checkpoint"),"frame")==TEXT("mine_surface")))'''),
        ('Link->Piers297=Link->Seals283&&Link->Hulls&&HasSills;', '''Link->Piers297=Link->Seals283&&Link->Hulls&&HasSills;
        Link->Plan373=Link->Piers297&&I(Data,"planRev")==1;
        Link->Meter373.Reset();Link->Ask373=0;Link->Asked373=false;'''),
        ('ReadLamp291(Data);Flow297(Data);','ReadLamp291(Data);Flow297(Data);\n    PierMeter373(Data);if(Link->Stopped)return;'),
        (flight,flight+'''
    const auto Wait373=Delay373(Link->Home281);
    if(Ahead&& !Wait373.IsEmpty())Label=TEXT("进港 · ")+Wait373;'''),
        ('E.Queue=I(Status,"queue");','E.Queue=I(Status,"queue");E.Delay373=Delay373(Status);'),
        ('else if(E.Queue>0)label=FString::Printf(TEXT("离港排队 · 前方 %d 艘"),E.Queue);',
         '''else if(E.Queue>0&&!E.Delay373.IsEmpty()&&FPlatformTime::Seconds()<=E.ValidTo)
        label=TEXT("离港 · ")+E.Delay373;
    else if(E.Queue>0)label=FString::Printf(TEXT("离港排队 · 前方 %d 艘"),E.Queue);'''))
    key='if(const int32 Ticket287=WFLane::ExitTicket287())'
    change('ClientHUD.cpp',
        ('FString ExitLabel287();','FString ExitLabel287();\nint32 HomeBay297();FString PierBrief373(int32&);void Divert373(int32,int32);'),
        (key,'''if(Bench==EBench::Helm){
        int32 Other373=0;const auto Sign373=WFLane::PierBrief373(Other373);
        if(!Sign373.IsEmpty())Key+=TEXT("|pier:")+Sign373+FString::FromInt(Other373);
    }
    '''+key))
    anchor='Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(34,22)[Controls];'
    change('Workbench298.inl',(anchor,anchor+'\n'+unit('pier_strip373.inl').strip()))
