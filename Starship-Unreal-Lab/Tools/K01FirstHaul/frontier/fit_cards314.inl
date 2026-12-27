    // During a conflict the unactionable invoice gives way to physically
    // viable alternatives. Regular purchases still use the existing signed quote.
    const int issue314=I(quote,"issue"),wallet314=I(D,"credits");
    const bool conflict314=before!=RigDraft&&!B(quote,"ok");
    if(conflict314){
        const FString reason314=!RigIssue.IsEmpty()?RigIssue:game.Cargo.Busy()?FString(TEXT("等待装卸归位")):S(quote,"reason");
        const bool metered314=(issue314==ZGBus::Power&&reason314.StartsWith(TEXT("供电缺")))||
                               (issue314==ZGBus::Heat&&reason314.StartsWith(TEXT("散热缺")));
        if(!metered314&&!reason314.IsEmpty())Kicker(Right,reason314,WFBenchColor::Amber);
        if(issue314&&price>wallet314)
            Kicker(Right,FString::Printf(TEXT("还差 %d CR"),price-wallet314),WFBenchColor::Amber);
        if(!game.Cargo.Busy()&&!game.Session.ReadOnly&&game.RemoteServices()&&game.Session.Dock()==TEXT("haven")){
            const int hold314=WFEconomy::Level(E,TEXT("hold"));
            const bool cold314=WFShipProfile::Current(E)==TEXT("cold_chain");
            const int reserved314=ZGBus::evaluate(0,hold314,cold314).Net-I(WFEconomy::Switchboard(D,0),"capacity");
            auto offers314=ZGFit314::suggest(before,RigDraft,pos,hold314,cold314,I(quote,"owned"),reserved314,wallet314,
                [&D](const ZGBus::Assembly& fit314){
                    const auto q314=WFEconomy::Switchboard(D,fit314.Hardware);
                    return B(q314,"ok")&&I(q314,"kw")==fit314.KW&&I(q314,"heat")==fit314.WattsOut&&
                        I(q314,"price")==fit314.Price&&I(q314,"capacity")==fit314.Net&&I(q314,"kg")==fit314.Mass;
                });
            if(offers314.Count>0){
                Kicker(Right,FString::Printf(TEXT("保留 %c 槽   ·   最少调整 %d 槽"),TCHAR('A'+pos),offers314.Rows[0].Changes));
            }
            for(int j314=0;j314<offers314.Count;++j314){
                const auto& fit314=offers314.Rows[j314].Rig;
                const int layout314=fit314.Hardware;
                FString steps314;
                for(int k314=0;k314<3;++k314){
                    const int a314=shown.slot(k314),b314=fit314.slot(k314);
                    if(a314==b314)continue;
                    if(!steps314.IsEmpty())steps314+=TEXT("     ");
                    steps314+=FString::Printf(TEXT("%c  %s → %s"),TCHAR('A'+k314),
                        a314?Device298(a314):TEXT("空"),b314?Device298(b314):TEXT("空"));
                }
                auto tile314=SNew(SVerticalBox);
                auto first314=SNew(SHorizontalBox);
                const auto caption314=FString::Printf(TEXT("试配 %d"),j314+1);
                first314->AddSlot().FillWidth(1.f)[WatchLabel(caption314,18,WFBenchColor::Good)];
                first314->AddSlot().AutoWidth()[WatchLabel(FString::Printf(TEXT("新购 %d CR"),fit314.Price),18,WFBenchColor::Text)];
                tile314->AddSlot().AutoHeight()[first314];
                tile314->AddSlot().AutoHeight().Padding(0,3)[WatchLabel(steps314,17,WFBenchColor::Text)];
                tile314->AddSlot().AutoHeight()[WatchLabel(FString::Printf(TEXT("净载 %d U     供电余量 %d kW     散热余量 %d kW"),
                    fit314.Net,ZGBus::FieldPower-fit314.KW,ZGBus::FieldHeat-fit314.WattsOut),16,WFBenchColor::Secondary)];
                TSharedRef<SWidget> body314=SNew(SBox).Padding(15,9)[tile314];
                Right->AddSlot().AutoHeight().Padding(0,4)[BenchButton(
                    FString::Printf(TEXT("bus:try:%d"),layout314),caption314,
                    [this,layout314,revision,hull](){
                        auto fresh314=WFEconomy::Switchboard(Runtime->Game->Session.Data(),layout314);
                        if(S(fresh314,"hull")==hull&&I(fresh314,"revision")==revision&&B(fresh314,"ok")){
                            UndoFit314=RigDraft;RigDraft=layout314;RigIssue.Empty();
                        }
                        Rebuild();
                    },true,false,false,false,EBenchControl::Action,18,true,body314)];
            }
        }
    }else{
        DuoRead(Right,TEXT("设备总重"),FString::Printf(TEXT("%d kg"),I(quote,"kg")),
             TEXT("空载加速"),FString::Printf(TEXT("%+.1f %%"),100.*(N(quote,"accel")-1.)));
        Ruling(Right,10.f);
        if(before==RigDraft&&RigIssue.IsEmpty())return;
        if(!RigIssue.IsEmpty())Line(Right,RigIssue,19);
        else if(game.Cargo.Busy())Line(Right,TEXT("等待装卸归位"),19);
        int orders314=0;
        for(int i314=0;i314<3;++i314){
            const int id314=shown.slot(i314);
            if(id314&&!(I(quote,"owned")&(1<<id314))){
                ++orders314;
                Row298(Right,FString::Printf(TEXT("%c   %s"),TCHAR('A'+i314),Device298(id314)),CR298(ZGBus::Modules[id314].Price),WFBenchColor::Secondary,true);
            }
        }
        if(orders314>1)Row298(Right,TEXT("新购合计"),CR298(price),WFBenchColor::Text,true);
    }
    if(UndoFit314>=0)
        BenchAction(TEXT("bus:undo"),TEXT("撤销试配"),[this](){RigDraft=UndoFit314;UndoFit314=-1;RigIssue.Empty();Rebuild();});
