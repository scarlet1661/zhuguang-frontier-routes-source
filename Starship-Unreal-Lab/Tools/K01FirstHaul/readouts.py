"""Kestrel bridge and dockside interactions: leave one visual owner for each
reading and tie shared commands to the controls already on screen."""
def apply(read,write,unit,patch,version):
    def cut(s,beg,end,new):
        a=s.index(beg)
        b=s.index(end,a+len(beg))
        return s[:a]+new+s[b:]
    f='WayfarerClientHUD.cpp'
    s=read(f)
    # No ghosts of the translucent walking HUD around a map or journal.
    s=patch(s,'[SNew(SBox).Visibility(G.Paused?EVisibility::Collapsed:EVisibility::SelfHitTestInvisible)[Left]];',
        '[SNew(SBox).Visibility(G.Paused||Panel==TEXT("map")||Panel==TEXT("journal")?EVisibility::Collapsed:EVisibility::SelfHitTestInvisible)[Left]];')
    s=patch(s,'G.Paused||(Workbench&&!ExtraServices)?EVisibility::Collapsed:',
               'G.Paused||Panel==TEXT("map")||Panel==TEXT("journal")||(Workbench&&!ExtraServices)?EVisibility::Collapsed:')
    s=patch(s,'Bar->AddSlot().AutoWidth().VAlign(VAlign_Center)[Exit];',
               'Bar->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(221)[Exit]];')
    s=patch(s,'TEXT("返回   M / Esc")','TEXT("返回   Esc")')
    s=patch(s,'        return FlightUI.Next;\n    }','''        if(!G.Seated&&!G.External&&!G.Aboard()&&FlightUI.Next==WFUI225::Copy(TEXT("hud.next.board"))){
            if(G.Flight.State.Dock==TEXT("haven")&&Person){
                const FVector Feet=Person->GetActorLocation();
                if(Feet.X< -1400.||Feet.Y>1200.||Feet.Y< -840.)return FString();
            }
            return TEXT("返回舷梯");
        }
        return FlightUI.Next;
    }''')
    s=patch(s,'        Add(TEXT("V"),G.External?', '        if(G.External||G.Seated||G.Aboard())Add(TEXT("V"),G.External?')
    # The feed is for watching the physical transfer. Leave only the
    # ownership split when personal stock and a consignment share a tray.
    s=patch(s,'        auto QuantityMark=Dynamic([this,Slot](){',
               '        auto OwnMark=[this,Slot]() -> FString {')
    s=cut(s,'                if(Own>0&&Own<=Count)return FString::Printf(TEXT("货位 %d','    LivePane=ImageWidget;', '''                if(Own>0&&Own<=Count)return FString::Printf(TEXT("自营  %d U"),Own);
            }
            return {};
        };
        auto QuantityMark=Dynamic(OwnMark,18);
        QuantityMark->SetAutoWrapText(false);
        Contents->AddSlot().HAlign(Slot?HAlign_Right:HAlign_Left).VAlign(VAlign_Bottom).Padding(27,7)[
            SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Padding(FMargin(9,3))
            .Visibility_Lambda([this,OwnMark](){
                if(SideFeed||!Runtime.IsValid()||!Runtime->Game||OwnMark().IsEmpty())return EVisibility::Collapsed;
                return EVisibility::HitTestInvisible;
            })[QuantityMark]
        ];
    }
''')
    # Docked prompt only. A glimpse of the seat should switch from
    # finding it to using it. Re-evaluate rather than caching a key label.
    s=patch(s,'if(!CompactFlight())return UI.Situation;', '''if(!CompactFlight()){
            const auto& Game=*Runtime->Game;
            if(!Game.Seated&&!Game.External&&!Game.Flight.State.Dock.IsEmpty()&&
               Game.Session.Stage()==TEXT("available")&&!Game.Session.ReadOnly&&!Game.Flight.SaveFailed&&!Game.ExitSaveFailed)
                return WFEconomy::PortName(Game.Flight.State.Dock);
            return UI.Situation;
        }''')
    write(f,s)
    f='WayfarerNavigation580.inl'
    s=read(f)
    s=cut(s,'        for(auto V:A(D,"taskLinks")){','            const bool Pressed=NavigationTask580==Id;', '''        // Group actual local offers by destination. Show one heading even
        // if other contracts are interleaved in the product catalogue.
        const auto Tasks=A(D,"taskLinks");
        auto Group=[](const Map& Task){
            if(S(Task,"stage")==TEXT("local"))return S(M(Task,"offer"),"destination");
            return FString();
        };
        TArray<FString> Groups;
        for(const auto& Entry:Tasks){
            const auto Task=Entry->AsObject();
            if(S(Task,"stage")!=TEXT("settled"))Groups.AddUnique(Group(Task));
        }
        int32 First=Groups.IndexOfByKey(Target);
        if(First>0){Groups.RemoveAt(First);Groups.Insert(Target,0);}
        for(const auto& Place:Groups){
          if(!Place.IsEmpty()){
            auto Band=SNew(SHorizontalBox);
            Band->AddSlot().FillWidth(1.f)[WatchLabel(WFEconomy::PortName(Place),18,Place==Target?WFBenchColor::Amber:WFBenchColor::Text)];
            if(Place==Groups[0])Band->AddSlot().AutoWidth()[WatchLabel(TEXT("货量"),16,WFBenchColor::Muted)];
            TaskList->AddSlot().AutoHeight().Padding(12,9,12,4)[Band];
            Ruling(TaskList,3.f);
          }
          for(const auto& V:Tasks){
            const auto Task=V->AsObject();
            const auto Stage=S(Task,"stage");
            if(Stage==TEXT("settled")||Group(Task)!=Place)continue;
            auto Id=S(Task,"id"),Action=S(Task,"nextAction");
            const FString Port=WFEconomy::PortName(S(Task,"targetId"));FString Caption=S(Task,"name");
            const auto Offer=M(Task,"offer");
            FString Indication;
            if(Stage==TEXT("remote"))Indication=S(Task,"targetId").IsEmpty()?TEXT("异地接单"):Port+TEXT("接单");
            else if(Stage==TEXT("loaded"))Indication=Port;
            else if(Stage==TEXT("accepted"))Indication=TEXT("已接单");
            else if(Has(Offer,"units"))Indication=FString::Printf(TEXT("%d U"),I(Offer,"units"));
''')
    s=patch(s,'[ButtonRow];\n        }\n        Right->AddSlot().FillHeight','[ButtonRow];\n          }\n        }\n        Right->AddSlot().FillHeight')
    # A settled selected destination has a heading above the tasks; keep a
    # separate action legible for another system or pending preview.
    s=patch(s,'Line(Right,TEXT("委托"),23);','')
    s=patch(s,'WatchLabel(WFEconomy::PortName(Place),18,Place==Target?',
        'WatchLabel(Place==Target?FString(TEXT("送往此地")):WFEconomy::PortName(Place),18,Place==Target?')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    s=cut(s,'                Left->AddSlot().AutoHeight().Padding(0,3)[BenchButton(TEXT("quay:next")','            Work298(Mid,Right);', '''                if(RepairSection||ReadingBerthBoard)
                    Left->AddSlot().AutoHeight().Padding(0,3)[BenchButton(TEXT("quay:next"),TEXT("下一趟"),[this](){BrowseReceivers();},
                        true,ReadingBerthBoard,false,false,EBenchControl::Row)];
            }
''')
    s=patch(s,'G.Cargo.Busy()?(G.Cargo.TransferOutbound()?TEXT("卸货"):TEXT("装货")):TEXT("船务")','G.Cargo.UsesCustomRig()?TEXT("船务"):TEXT("红隼")')
    s=patch(s,'if(!Cargo.Busy())Row298(Right,S(Bound,"name"),FString::Printf(TEXT("%d U"),I(Bound,"units")));',
             'if(!Cargo.Busy())Line(Right,S(Bound,"name"),22);')
    write(f,s)

    # The wide PFD and three physical instruments sit in *one* field
    # of view. Each has one purpose. Shared source data and alarms survive.
    f='WayfarerKestrelDisplayFace.inl'
    s=read(f)
    s=cut(s,'}else{ Text(30,28,TEXT("主飞行")','    }// Attitude','''}else{
        Text(30,28,S.CurrentPort,34,Main,518);
        Text(985,28,TEXT("已停靠"),27,Teal,224,true);
''')
    s=cut(s,'Text(29,386,TEXT("货舱")','Text(800,386,TEXT("横滚")','''if(S.Limited){
    Text(29,386,TEXT("限速"),23,Marks,64);
    Text(224,386,FString::Printf(TEXT("%.0f"),S.Limit),27,Warn,124,true);
}
''')
    s=cut(s,'Text(30,474,S.Docked?S.CurrentPort','}else if(Index==1){','''// Never echo the two docked action buttons. A failed save or an
// interlock still outranks route information.
const bool ShowOrder=!S.ContractDestination.IsEmpty() &&
    (S.Docked ? S.ContractDestination!=S.CurrentPort : S.ContractDestination!=S.Destination);
const bool PreviewLeg=S.Docked && !S.Destination.IsEmpty() && S.Destination!=S.CurrentPort;
if(!Awake)Text(30,474,S.Mode,26,Warn,520);
else if(S.Docked && !S.Next.IsEmpty() &&
    S.NextId!=TEXT("sit")&&S.NextId!=TEXT("choose")&&S.NextId!=TEXT("depart")&&
    S.NextId!=TEXT("load")&&S.NextId!=TEXT("deliver")&&S.NextId!=TEXT("next_order"))
        Text(30,474,S.Next,25,Sub,565);
else if(S.ApproachLeadSpeed>=0.)
    Text(30,474,FString::Printf(TEXT("1 秒后约  %.0f m/s"),S.ApproachLeadSpeed),28,Teal,473);
else Text(30,474,TEXT("当地水平"),23,Marks,196);
if(ShowOrder || PreviewLeg){
    Text(621,474,ShowOrder?TEXT("交付地"):TEXT("预选航段"),23,Marks,135);
    Text(996,474,ShowOrder?S.ContractDestination:S.Destination,30,Main,227,true);
}
''')
    s=cut(s,'    Text(32,91,TEXT("推进")','}else if(Index==2){','''    auto Pair=[&](double X,double Y,const FString& Name,const FString& State,bool Issue){
        Text(X,Y,Name,30,Sub,189);
        Text(X+437,Y,State,42,Issue?Warn:Main,237,true);
    };
    Line(509,90,509,373,Rule,1);
    Line(30,219,993,219,Rule,1);
    Pair(34,135,TEXT("推进"),S.Propulsion,false);
    Pair(551,135,TEXT("冷却"),S.Cooling,false);
    Pair(34,306,TEXT("泵 C-02"),S.Pump,S.Fault);
    Pair(551,306,TEXT("舱内照明"),S.Lighting,false);
    if(!S.Limits.IsEmpty() && (S.Limited || S.Fault || S.Limits!=TEXT("无运行限制"))){
        Line(30,395,995,395,Rule,1);
        Text(32,449,S.Limits,30,S.Limited?Warn:Sub,944);
    }
''')
    s=patch(s,'Text(971,28,S.Docked?S.CurrentPort:S.Destination,34,Sub,584,true);','')
    s=patch(s,'}else Text(40,466,S.Mode,36,Teal,935);','}')
    s=patch(s,'Text(991,28,S.Mode,25,Teal,380,true);','')
    s=cut(s,'    Text(691,145,TEXT("航向")','\n}', '''    if(Guidance){
        Text(699,140,TEXT("相对方位"),26,Marks,294);
        Text(700,200,FString::Printf(TEXT("%+.0f°"),S.Guide.RightDegrees),45,Main,298);
        Text(691,269,S.Destination,30,Main,292);
        Text(691,320,S.Distance,26,Sub,301);
        Line(28,441,994,441,Rule,1);
        Text(30,470,WFGuide::Text(S.Guide),25,Sub,932);
    }else if(!S.Destination.IsEmpty()&&S.Destination!=S.CurrentPort){
        Text(682,199,S.Distance,30,Main,312);
        if(S.Eta>=0.)Text(682,276,FString::Printf(TEXT("剩余 %.0f s"),S.Eta),27,Teal,310);
    }''')
    write(f,s)
    f='WayfarerInstrument225.h'
    s=read(f)
    s=patch(s,'    Text(267,27,Mode,30,S.AlertId==', '''    const bool Plot=Near && S.Auto && S.FreightStrip && S.Alert.IsEmpty() && S.HasBerthPlot &&
        (S.ModeId==TEXT("cruise")||S.ModeId==TEXT("docking")||S.ModeId==TEXT("arrive"));
    if(!Near||S.AlertId==TEXT("ramp")) Text(267,27,Mode,30,S.AlertId==''')
    s=patch(s,'        if(Staged)Text(703,27,FString(TEXT("距港 "))+WFUI225::Metres(S.Guide.Distance),31,Main,230,true);',
        '        if(Plot && !(S.ModeId==TEXT("docking")&&FMath::Abs(FRotator::NormalizeAxis(S.Heading))<=.5&&S.BerthDelta.Z<0))Text(703,27,FString(TEXT("距泊位 "))+WFUI225::Metres(S.Guide.Distance),30,Main,283,true);')
    s=patch(s,'        else Text(703,27,WFUI225::Metres(S.Guide.Distance),37,Main,218,true);','')
    s=cut(s,'    }else if(S.DynamicVisible)Text(703,27,S.Auto?', '\n};\nBox(0,0,1024,512,Bg);','''    }
    if(S.DynamicVisible){
        const FString Assist=S.Auto?TEXT("自动"):TEXT("手动");
        if(Plot||!Mode.Contains(Assist))Text(991,27,Assist,30,ResultColor,199,true);
    }''')
    s=cut(s,'    Text(399,105,(Decel?', '    Text(266,184,','''    if(Decel)Text(399,105,TEXT("减速"),28,Teal,163,true);
''')
    s=cut(s,'    const FString Stage1=Turning?', '    // Top view.', '''    if(Turning){
        Text(34,311,TEXT("剩余转角"),29,Sub,237);
        Text(394,361,FString::Printf(TEXT("%d°"),FMath::CeilToInt(Turn)),59,Gold,283,true);
    }else if(!Reversing){
        Text(34,311,TEXT("距调头区"),29,Sub,237);
        Text(394,361,WFUI225::Metres(FMath::Max(0.,-double(S.BerthDelta.Z)-S.TurnGate)),52,Main,317,true);
    }else{
        Text(34,311,TEXT("距泊位"),29,Sub,216);
        Text(394,361,WFUI225::Metres(Range),54,Teal,317,true);
    }
''')
    s=patch(s,'TEXT("自动停靠   可离座")','TEXT("可离座")')
    write(f,s)
