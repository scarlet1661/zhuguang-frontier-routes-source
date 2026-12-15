"""K-01 ship/shore chart. Use live actor and cargo transforms, never the clipped
6.8 m room rectangles. C03 keeps its own deck and interaction controller.
"""
def apply(read,write,unit,patch,version):
    def section(s,a,b,new):
        i=s.index(a)
        return s[:i]+new+s[s.index(b,i+len(a)):]
    f='WayfarerClientHUD.cpp'
    s=section(read(f),'        auto& Game=*Runtime->Game;auto Size=G.GetLocalSize();','\n    }\nprivate:',unit('compass_deck.inl'))
    s=patch(s,'        if(Panel==TEXT("map")){auto Body=SNew(SVerticalBox);Line(Body,TEXT("舰内导览"),26);',
      '''        if(Panel==TEXT("map")&&!(Runtime->VesselBinding&&Runtime->VesselBinding->IsC03())){
            TGuardValue<bool> InDesk(BuildingWorkbenchColumns,true);
            const FVector Feet=Runtime->Player?Runtime->Player->GetActorLocation():FVector(G.Feet.Z*100,G.Feet.X*100,G.Feet.Y*100);
            const bool Shore=!G.Flight.State.Dock.IsEmpty()&&(Feet.X< -1320.||Feet.X>1140.||Feet.Y>765.||Feet.Y< -710.);
            auto Sheet=SNew(SVerticalBox);
            auto Bar=SNew(SHorizontalBox);
            Bar->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Shore?WFEconomy::PortName(G.Flight.State.Dock):FString(TEXT("红隼")),32,WFBenchColor::Text)];
            Bar->AddSlot().FillWidth(1).VAlign(VAlign_Center).Padding(26,5,0,0)
                [WatchLabel(Shore?TEXT("泊位导览"):TEXT("舱内导览"),19,WFBenchColor::Secondary)];
            auto Exit=SNew(SVerticalBox);
            Cmd(Exit,TEXT("返回   M / Esc"),TEXT("close"));
            Bar->AddSlot().AutoWidth().VAlign(VAlign_Center)[Exit];
            Sheet->AddSlot().AutoHeight()[Bar];
            Ruling(Sheet,12.f);
            Sheet->AddSlot().FillHeight(1.f)[SNew(SWayfarerDeck).Runtime(Runtime.Get()).Font(Font)];
            Ruling(Sheet,10.f);
            auto Legend=SNew(SHorizontalBox);
            Legend->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("▲  当前位置"),18,WFBenchColor::Amber)];
            Legend->AddSlot().FillWidth(1).Padding(36,0,0,0).VAlign(VAlign_Center)
                [WatchLabel(Shore?TEXT("○  登船口"):TEXT("○  当前目标"),18,WFBenchColor::Good)];
            if(!Shore&&G.Session.Stage()!=TEXT("available"))
                Legend->AddSlot().AutoWidth().VAlign(VAlign_Center)[Dynamic([this](){return BriefObjective();},18)];
            Sheet->AddSlot().AutoHeight()[Legend];
            Root->AddSlot().Padding(FMargin(32,36))[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
                [SNew(SBox).WidthOverride(1728).HeightOverride(974)
                [NavEdge(Sheet,WFBenchColor::ELeaf::Desk,FMargin(60,32))]]];
            return;
        }
        if(Panel==TEXT("map")){auto Body=SNew(SVerticalBox);Line(Body,TEXT("舰内导览"),26);''')
    s=section(s,'            Root->AddSlot().HAlign(SurfaceWalk?HAlign_Left','\n        }','''            auto KeyPair=SNew(SHorizontalBox);
            KeyPair->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox)
                .Visibility_Lambda([this](){return Hint().StartsWith(TEXT("E "))?EVisibility::HitTestInvisible:EVisibility::Collapsed;})
                .Padding(FMargin(0,0,14,0))[KeycapFolio(TEXT("E"),true)]];
            KeyPair->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(STextBlock).Text_Lambda([this](){
                auto Action=Hint();Action.RemoveFromStart(TEXT("E "));return T(Action);})
                .Font(Style(18)).ColorAndOpacity(WFBenchColor::Text).AutoWrapText(false)];
            Root->AddSlot().HAlign(SurfaceWalk?HAlign_Left:HAlign_Center).VAlign(SurfaceWalk?VAlign_Bottom:VAlign_Center)
                .Padding(SurfaceWalk?FMargin(32,0,0,32):FMargin(0,140,0,0))
                [SNew(SBox).Visibility_Lambda([this](){return Hint().IsEmpty()?EVisibility::Collapsed:EVisibility::HitTestInvisible;})
                    [NavEdge(KeyPair,WFBenchColor::ELeaf::Strip,FMargin(16,11))]];''')
    s=patch(s,'        return FlightUI.Next;\n    }','''        if(Person&&!G.Seated&&!G.External&&Runtime->InteractionTarget()==TEXT("seat")&&
            FlightUI.Next==WFUI225::Copy(TEXT("hud.next.sit")))return {};
        return FlightUI.Next;
    }''')
    # At the pause surface keep actions, accessibility and any blocking save
    # failure adjacent. Current credits are already in the title credits leaf.
    s=section(s,'            auto Body=SNew(SVerticalBox);if(G.Paused){Line(Body,TEXT("逐光：边境航线"),30);','\n            else {Line(Body,Panel==TEXT("journal")?', '''            auto Body=SNew(SVerticalBox);
            if(G.Paused){
                TGuardValue<bool> InDesk(BuildingWorkbenchColumns,true);
                const bool InFlight=G.Flight.State.Dock.IsEmpty();
                auto Heading=InFlight?FString(TEXT("航行中")):WFEconomy::PortName(G.Flight.State.Dock);
                Body->AddSlot().AutoHeight()[WatchLabel(Heading,18,WFBenchColor::Secondary)];
                Body->AddSlot().AutoHeight().Padding(0,7,0,11)[WatchLabel(TEXT("逐光"),34,WFBenchColor::Text)];
                Ruling(Body,15.f);
                Cmd(Body,G.Started?TEXT("继续游戏"):TEXT("进入游戏"),TEXT("resume"),true,FString(),false,true);
                Body->AddSlot().AutoHeight().Padding(0,4)[Button(Motion->Reduced?TEXT("减少动态效果    开"):TEXT("减少动态效果    关"),
                    [this](){SetReducedMotion(!Motion->Reduced,true);Rebuild();})];
                Cmd(Body,TEXT("报告问题   F8"),TEXT("report"));
                Ruling(Body,15.f);
                Cmd(Body,TEXT("保存并退出"),TEXT("quit"));
                if(G.ExitSaveFailed)Line(Body,WFUI225::Copy(TEXT("hud.alert.exit_save_failed")));
            }''')
    s=section(s,'            if(G.Paused)Root->AddSlot().HAlign(HAlign_Center)','\n            else if(Panel==TEXT("crew"))Root->AddSlot()', '''            if(G.Paused){
                auto Actions=SNew(SBox).WidthOverride(392).MaxDesiredHeight(670)[SAssignNew(Scroll,SScrollBox)+SScrollBox::Slot()[Body]];
                Root->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(66,32,0,32)
                    [NavEdge(Actions,WFBenchColor::ELeaf::Dispatch,FMargin(34,32))];
            }''')
    write(f,s)
