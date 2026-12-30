// ZG-DESK-118. The second public project: survey, haul, make. One row per stage and all of them on one scale, so a row
// can be seen not to run past the row above it. Reads board.baton only. Shares, limits and pay are the port's.
int32 Project118=-1,Rock118=-1,Bore118=4,Make118=0,Drop118=0;
void Open118(){Project118=1;WatchReturn.Reset();QuaySheet=5;DockPage(TEXT("joint"));}
static FString Clock118(int32 s){return FString::Printf(TEXT("%d:%02d"),s/60,s%60);}
// The port tells when a core is up in its own seconds. A shift has 120 of them.
static int32 Wait118(int32 until,int32 shift){return FMath::Max(0,until-(shift+1)*120+WFLane::ShiftSeconds());}
static Map Claim118(const Map& work,const TCHAR* stage){
    for(const auto& v:A(work,"claims"))if(S(v->AsObject(),"stage")==stage)return v->AsObject();
    return nullptr;
}
// Solid: done. Dashed: somebody is on it. Corners: open to anyone. Dark: the stage above has not come that far.
TSharedRef<SWidget> Cell118(int32 what,FLinearColor ink,float high=28.f){
    if(what==0||what==3)return GaugeRail(0,high,what?FLinearColor(.055f,.072f,.082f,1.f):ink);
    return SNew(SBox).HeightOverride(high)[SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush(TEXT("NoBrush")))
        .Padding(0).ColorAndOpacity(ink)[SNew(SBerth60).What(what)]];
}
void Stage118(TSharedRef<SVerticalBox> sheet,const Map& work,const char* key,const FString& name,int32 due,int32 ready,const FString& waiting){
    const auto mint=WFBenchColor::Good,amber=WFBenchColor::Amber,ink=WFBenchColor::Text,dim=WFBenchColor::Secondary;
    const FString stage=UTF8_TO_TCHAR(key);
    const int32 need=I(work,"need"),done=I(work,stage==TEXT("pick")?"picked":stage==TEXT("haul")?"hauled":"milled");
    const int32 own=FMath::Min(done,I(M(work,"mine"),key)),open=FMath::Max(0,ready-done-due);
    const auto claim=Claim118(work,*stage);
    const int32 mine=claim&&S(claim,"phase")==TEXT("open")?FMath::Min(due,I(claim,"units")-I(claim,"done")):0;
    auto title=SNew(SVerticalBox);
    auto head=SNew(SHorizontalBox)+SHorizontalBox::Slot().AutoWidth()[WatchLabel(name,21,ink)];
    if(own)head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8,0,0,0)[WatchLabel(TEXT("我 ")+FString::FromInt(own),17,amber)];
    title->AddSlot().AutoHeight()[head];
    if(done<need)title->AddSlot().AutoHeight()[WatchLabel(FString::Printf(TEXT("%d CR / U"),I(M(work,"rates"),key)),17,dim)];
    auto cells=SNew(SHorizontalBox);
    for(int32 i=0;i<need;++i){
        const int32 at=i-done;
        const int32 what=at<0?0:at<due?1:at<due+open?2:3;
        const bool own118=what==0?i<own:what==1&&at<mine;
        if(i==need/2)cells->AddSlot().AutoWidth()[SNew(SBox).WidthOverride(6)];      // one ship's load on either side
        cells->AddSlot().FillWidth(1).Padding(0,0,3,0)[Cell118(what,own118?amber:what==2?ink:mint)];
    }
    auto count=SNew(SVerticalBox);
    count->AddSlot().AutoHeight().HAlign(HAlign_Right)[WatchLabel(FString::Printf(TEXT("%d / %d U"),done,need),21,done==need?mint:ink,true)];
    if(done<need)count->AddSlot().AutoHeight().HAlign(HAlign_Right)[WatchLabel(open?TEXT("可接 ")+Units60(open):
        due?TEXT("认领中 ")+Units60(due):waiting,17,open?ink:due?dim:amber)];
    sheet->AddSlot().AutoHeight().Padding(0,11)[SNew(SBox).HeightOverride(50)[SNew(SHorizontalBox)
        +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(134)[title]]
        +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[cells]
        +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(132)[count]]]];
}
// The four faces the project surveys, drawn like the pilot's own survey. What a core has shown is known to everybody.
void Survey118(TSharedRef<SVerticalBox> sheet,TSharedRef<SVerticalBox> side,const Map& work,int32 shift,bool edit,bool lead){
    const auto mint=WFBenchColor::Good,amber=WFBenchColor::Amber,ink=WFBenchColor::Text,dim=WFBenchColor::Secondary;
    const auto rigs=A(work,"rigs");
    const int32 bench=I(work,"face");
    const auto rig=[&rigs](int32 i){return rigs[i]->AsObject();};
    int32 busy=0;
    for(int32 i=0;i<4;++i)for(const auto& v:A(rig(i),"cores")){const auto c=v->AsObject();if(B(c,"own"))busy=FMath::Max(1,I(c,"until"));}
    if(Rock118<0){
        Rock118=0;
        for(int32 i=3;i>=0;--i)if(!Has(rig(i),"held"))Rock118=i;
        for(int32 i=0;i<4;++i)if(S(rig(i),"held")==TEXT("mine"))Rock118=i;
    }
    const int32 rock=Rock118;
    auto faces=SNew(SHorizontalBox);
    for(int32 i=0;i<4;++i){
        const FString held=S(rig(i),"held"),name=UTF8_TO_TCHAR(ZGAssay::Sites[i].Id);
        const int32 left=7-A(rig(i),"cores").Num();
        auto column=SNew(SVerticalBox);
        column->AddSlot().AutoHeight()[BenchButton(TEXT("baton:face:")+name,name,[this,i](){Rock118=i;Rebuild();},true,rock==i,false,false,EBenchControl::Tab)];
        column->AddSlot().AutoHeight().Padding(14,4,0,0)[WatchLabel(held==TEXT("other")?FString(TEXT("有人在钻")):
            left?FString::Printf(TEXT("余 %d 孔"),left):FString(TEXT("已钻完")),16,held==TEXT("other")||!left?dim:held==TEXT("mine")?amber:ink)];
        faces->AddSlot().FillWidth(1).Padding(1,2)[column];
    }
    sheet->AddSlot().AutoHeight().Padding(0,4,0,8)[faces];
    TFunction<void(int)> choose=[this](int i){Bore118=FMath::Clamp(i,1,7);Rebuild();};
    sheet->AddSlot().AutoHeight()[SNew(SBox).HeightOverride(196)
        [SNew(SWayfarerVein).Font(Font).Mine(rock).Bench(bench).Lane(Bore118).Choose(choose)]];
    // One key per hole under its trace, which marks the chosen one. What the core has shown stands on it.
    Map found[8];
    for(const auto& v:A(rig(rock),"cores")){const auto c=v->AsObject();const int32 n=I(c,"line");if(n>0&&n<8)found[n]=c;}
    auto holes=SNew(SHorizontalBox);
    for(int32 n=1;n<8;++n){
        const auto core=found[n];
        const int32 units=Has(core,"credited")?I(core,"credited"):I(core,"units");
        const bool turning=Has(core,"until");
        auto body=SNew(SVerticalBox);
        body->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0,7,0,0)[WatchLabel(!core?FString(TEXT("—")):turning?FString(TEXT("取芯中")):
            FString::Printf(TEXT("%.1f%%"),I(core,"metal")*.01),19,!core||(!units&&!turning)?dim:units?mint:ink)];
        TSharedRef<SWidget> under=WatchLabel(units?TEXT("+")+Units60(units):core?FString(I(core,"metal")>=I(work,"grade")?TEXT("未计入"):TEXT("未达标")):FString(),17,units?mint:dim);
        if(turning)under=Dynamic([until=I(core,"until"),shift](){return Clock118(Wait118(until,shift));},17);
        body->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0,1,0,8)[SNew(SBox).MinDesiredHeight(26)[under]];
        holes->AddSlot().FillWidth(1)[BenchButton(TEXT("baton:hole:")+FString::FromInt(n),FString(),[this,n](){Bore118=n;Rebuild();},
            true,false,false,false,EBenchControl::Tab,19,true,body)];
    }
    sheet->AddSlot().AutoHeight()[holes];

    const auto b=ZGAssay::face(rock,bench,Bore118);
    Topic(side,FString::Printf(TEXT("%s   /   钻位 %02d"),UTF8_TO_TCHAR(ZGAssay::Sites[rock].Id),Bore118),26);
    Row298(side,TEXT("回波"),FString::Printf(TEXT("%d  /  100"),ZGAssay::response(b)),ink,true);
    Row298(side,TEXT("矿层厚度"),FString::Printf(TEXT("%.2f m"),ZGAssay::width(b)*.01),ink,true);
    Row298(side,TEXT("金属合格线"),FString::Printf(TEXT("%d%%"),I(work,"grade")/100),ink,true);
    if(busy)side->AddSlot().AutoHeight().Padding(0,12)[Dynamic([busy,shift](){return TEXT("取芯中   ")+Clock118(Wait118(busy,shift));},23)];
    else if(S(rig(rock),"held")!=TEXT("other")&&!found[Bore118]){
        auto req=Make({{"port","mine_surface"},{"kind","baton_drill"},{"site",rock},{"line",Bore118}});
        BenchAction(TEXT("baton:bore"),FString::Printf(TEXT("取芯   %d s"),b.Drill),[this,req](){WFLane::QuaySubmit(req);Rebuild();},edit,lead);
    }
}
bool Baton118(TSharedRef<SVerticalBox> sheet,TSharedRef<SVerticalBox> side,const Map& board,bool edit){
    const auto work=M(board,"baton");
    const int32 need=I(work,"need");
    if(need!=24){Project118=-1;Drop118=Make118=0;return false;}
    const auto mint=WFBenchColor::Good,amber=WFBenchColor::Amber,ink=WFBenchColor::Text,dim=WFBenchColor::Secondary;
    const bool built=B(work,"online"),calling=A(M(board,"relief"),"calls").Num()>0;
    if(Project118<0)Project118=built||calling?0:1;
    auto pair=SNew(SHorizontalBox);
    for(int32 i=0;i<2;++i)pair->AddSlot().AutoWidth().Padding(0,0,9,0)[BenchButton(i?TEXT("baton:racks"):TEXT("baton:depot"),
        i?TEXT("原料架"):calling?TEXT("周转库   缺料"):TEXT("周转库"),[this,i](){Give284=0;Drop118=0;Project118=i;Rebuild();},
        true,i==Project118,false,false,EBenchControl::Tab)];
    // Close under the row of tabs: the middle does not scroll, and the depot's page needs nearly all of it.
    sheet->AddSlot().AutoHeight().Padding(0,-6,0,2)[pair];
    if(!Project118)return false;

    auto& pilot=*Runtime->Game;
    const FString dock=S(board,"port");
    const bool haven=dock==TEXT("haven");
    const auto earned=M(work,"mine"),rack=M(board,haven?"ore":"parts");
    const int32 shift=I(board,"shift"),picked=I(work,"picked"),hauled=I(work,"hauled"),milled=I(work,"milled");
    const int32 coming=I(work,"coming"),running=I(work,"running"),left=I(work,"left");
    auto top=SNew(SHorizontalBox);
    top->AddSlot().FillWidth(1)[WatchLabel(FString::Printf(TEXT("%s   启明矿料架、石脊备件架各 +%d U"),
        built?TEXT("已建成"):TEXT("建成后"),I(work,"extra")),18,built?mint:dim)];
    if(I(work,"crew")>1)top->AddSlot().AutoWidth()[WatchLabel(FString::Printf(TEXT("%d 人接力"),I(work,"crew")),18,dim)];
    sheet->AddSlot().AutoHeight().Padding(0,8,0,4)[top];
    Stage118(sheet,work,"pick",TEXT("选料"),0,need,FString());
    Stage118(sheet,work,"haul",TEXT("运矿"),coming,picked,TEXT("等选料"));
    Stage118(sheet,work,"mill",TEXT("制件"),running,hauled,TEXT("等矿料"));

    auto key=SNew(SHorizontalBox);
    const TCHAR* name[]={TEXT("完成"),TEXT("认领中"),TEXT("可接"),TEXT("我的")};
    for(int32 i=0;i<4;i+=built?3:1)key->AddSlot().AutoWidth().Padding(0,0,30,0)[SNew(SHorizontalBox)
        +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,9,0)[SNew(SBox).WidthOverride(22)[Cell118(i%3,i==3?amber:i==2?ink:mint,20.f)]]
        +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(name[i],17,dim)]];
    sheet->AddSlot().AutoHeight().Padding(0,8,0,10)[key];

    const auto issue=WFLane::QuayIssue();
    if(!issue.IsEmpty())Kicker(side,issue,amber);
    if(built){
        Topic(side,TEXT("已投用"),32,mint);
        LeadAmount(side,haven?TEXT("启明矿料架"):TEXT("石脊备件架"),FString::FromInt(I(rack,"capacity")),TEXT("U"),ink,43);
        if(I(earned,"paid"))Row298(side,TEXT("本项目所得"),CR298(I(earned,"paid")),mint);
        return true;
    }
    const auto load=Claim118(work,TEXT("haul")),job=Claim118(work,TEXT("mill")),offer=M(work,"haul");
    const bool held=load&&S(load,"phase")==TEXT("open");
    const int32 rest=I(load,"units")-I(load,"done"),number=I(load,"number");

    // Below the rows the place where the next piece of work is done: the faces, afterwards the pile beside the benches.
    const bool survey=!haven&&picked<need&&A(work,"rigs").Num()==4;
    if(!survey){
        key->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center)[WatchLabel(TEXT("启明港"),17,dim)];
        const int32 ready=hauled-milled;
        auto& seen=Lines60.FindOrAdd(TEXT("baton"));
        const double now=FPlatformTime::Seconds();
        if(seen.Number&&ready>seen.Ready){seen.Fresh=ready-seen.Ready;seen.Landed=now;}
        if(seen.Number&&milled>seen.Made)seen.Turned=now;
        seen.Number=1;seen.Ready=ready;seen.Made=milled;
        sheet->AddSlot().AutoHeight()[SNew(SBox).HeightOverride(379)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[
            SNew(SLine60).Ready(ready).OwnReady(I(job,"units")-I(job,"done")).Due(coming).OwnDue(held?rest:0).Short(picked-hauled-coming)
                .Fresh(seen.Fresh).Run(running>0&&!B(work,"busy")).Motion(!Motion->Reduced).Landed(seen.Landed).Turned(seen.Turned)]]];
    }

    // The load this pilot has a place for, wherever it is. One claim, one order.
    const bool bound=load&&S(load,"job")==pilot.Session.ContractId(),packing=pilot.Session.Stage()==TEXT("loading");
    if(!held||number!=Drop118)Drop118=0;
    if(held){
        Row298(side,TEXT("我的矿料"),(!bound?TEXT("已留位 "):haven?TEXT("待入库 "):pilot.Cargo.Busy()?TEXT("装货中 "):packing?TEXT("待装 "):TEXT("已装船 "))+Units60(rest),amber);
        Deadline60(side,TEXT("留位剩余"),I(load,"left"));
    }else if(load)Kicker(side,TEXT("留位已过，到港再核余量"),amber);
    const bool offered=!haven&&Has(offer,"job")&&S(offer,"job")==pilot.Session.ContractId();
    if(offered){
        const int32 n=I(offer,"units"),plain=I(offer,"load")-n;
        Topic(side,TEXT("这趟矿料   ")+Units60(I(offer,"load")),26);
        Row298(side,TEXT("另付"),CR298(n*I(M(work,"rates"),"haul")),mint);
        if(plain>0)Row298(side,TEXT("照常入库"),Units60(plain),dim);
        Row298(side,TEXT("留位"),FString::Printf(TEXT("约 %d 分钟"),I(M(work,"hold"),"haul")*2));
        auto req=Make({{"port",dock},{"kind","baton_haul"},{"job",S(offer,"job")},{"units",n}});
        BenchAction(TEXT("baton:haul"),TEXT("留给原料架   ")+Units60(n),[this,req](){WFLane::QuaySubmit(req);Rebuild();},edit,true);
    }
    const bool here=held&&!haven;
    if(here&&Drop118){
        auto req=Make({{"port",dock},{"kind","baton_release"},{"claim",number}});
        Row298(side,TEXT("放弃另付"),CR298(rest*I(M(work,"rates"),"haul")),amber);
        Row298(side,TEXT("运单与运费"),TEXT("不变"));
        BenchAction(TEXT("baton:keep"),TEXT("不让出"),[this](){Drop118=0;Rebuild();},true,true);
        BenchAction(TEXT("baton:giveBack"),TEXT("确认让出，本单不能再认领"),[this,req](){Drop118=0;WFLane::QuaySubmit(req);Rebuild();},edit);
    }else if(here){
        if(bound&&packing)BenchAction(TEXT("baton:pack"),TEXT("查看待装货物"),[this](){DockPage(TEXT("orders"));},edit,true);
        else if(bound&&!pilot.Cargo.Busy()&&DockReady())BenchAction(TEXT("baton:depart"),TEXT("去启航"),[this](){Switch298(EBench::Helm);},true,true);
        BenchAction(TEXT("baton:drop"),TEXT("让出认领"),[this,number](){Drop118=number;Rebuild();},edit);
    }
    // Same free flight as the depot page: no order, no booking.
    const auto fly=[&](const TCHAR* id,const TCHAR* port,const FString& to,bool first){
        if(!pilot.Session.FreeFlight()||pilot.Session.Dock()!=dock)return;
        const bool set=pilot.Flight.Destination==port;
        BenchAction(id,set?to+TEXT("  ·  已设航"):TEXT("设航至")+to,[this,port](){
            if(Runtime->Game->ChooseDestination(port))Switch298(EBench::Helm);
            Rebuild();
        },edit&&!set&&pilot.RemoteServices()&&!pilot.Cargo.Busy()&&!Has(pilot.Session.Data(),"lane_pending"),first);
    };
    const bool clear=!offered&&!here;
    const int32 carry=FMath::Max(0,picked-hauled-coming),stock=hauled-milled-running,bench=I(work,"bench");
    if(left<=0&&!load&&!job)Topic(side,TEXT("个人份额已满"),29,mint);
    else if(!haven){
        if(survey&&left>0){
            if(load||offered)Ruling(side,11);
            Survey118(sheet,side,work,shift,edit,clear);
        }
        if(left>0&&!load&&carry>0&&pilot.Session.Stage()==TEXT("available")&&!pilot.Cargo.Busy())
            BenchAction(TEXT("baton:order"),TEXT("查看运矿委托   12 U"),[this](){
                DockPage(TEXT("orders"));
                if(B(Runtime->Game->Session.OrderOffer(TEXT("mine_ore")),"acceptable")){OrderPreview=TEXT("mine_ore");Rebuild();}
            },edit,!survey);
        else if(clear&&!survey&&!load){
            if(!stock)Topic(side,TEXT("矿料已有人接运"),26,mint);
            else fly(TEXT("baton:haven"),TEXT("haven"),TEXT("启明港"),true);
        }
    }else{
        if(load&&(job||bench>0))Ruling(side,11);
        if(job){
            if(B(work,"busy"))Topic(side,TEXT("等工位"),26,amber);
            else{
                auto line=SNew(SHorizontalBox);
                line->AddSlot().FillWidth(1)[WatchLabel(TEXT("加工中"),26,ink)];
                line->AddSlot().AutoWidth().VAlign(VAlign_Center)[Dynamic([](){return Clock118(WFLane::ShiftSeconds());},22)];
                side->AddSlot().AutoHeight().Padding(0,0,0,12)[line];
            }
            Row298(side,TEXT("我的工位"),FString::Printf(TEXT("%d / %d U"),I(job,"done"),I(job,"units")));
            Kicker(side,TEXT("离港即停工"),amber);
            auto req=Make({{"port",dock},{"kind","baton_release"},{"claim",I(job,"number")}});
            BenchAction(TEXT("baton:leave"),TEXT("让出工位"),[this,req](){WFLane::QuaySubmit(req);Rebuild();},edit);
        }else if(bench>0){
            if(Make118<=0||Make118>bench)Make118=bench;
            const int32 n=FMath::Max(2,Make118/2*2),pace=FMath::Max(1,I(work,"pace"));
            auto rail=SNew(SHorizontalBox);
            rail->AddSlot().AutoWidth()[BenchButton(TEXT("baton:less"),TEXT("−"),[this,n](){Make118=n-2;Rebuild();},edit&&n>2)];
            rail->AddSlot().FillWidth(1).VAlign(VAlign_Center).HAlign(HAlign_Center)[WatchLabel(FString::Printf(TEXT("制件   %d / %d U"),n,bench),23,ink)];
            rail->AddSlot().AutoWidth()[BenchButton(TEXT("baton:more"),TEXT("+"),[this,n](){Make118=n+2;Rebuild();},edit&&n+2<=bench)];
            side->AddSlot().AutoHeight().Padding(0,2,0,9)[rail];
            Row298(side,TEXT("报酬"),CR298(n*I(M(work,"rates"),"mill")),mint);
            Row298(side,TEXT("需停靠"),FString::Printf(TEXT("约 %d 分钟"),FMath::DivideAndRoundUp(n,pace)*2));
            if(bench<FMath::Min(12,stock))Row298(side,TEXT("个人份额"),TEXT("还剩 ")+Units60(left),dim);
            auto req=Make({{"port",dock},{"kind","baton_mill"},{"units",n}});
            BenchAction(TEXT("baton:mill"),TEXT("认领工位   ")+Units60(n),[this,req](){Make118=0;WFLane::QuaySubmit(req);Rebuild();},edit,true);
        }else if(!load)Topic(side,running>0?TEXT("工位已认领完"):TEXT("等矿料到港"),29);
        if(bound&&held)BenchAction(TEXT("baton:land"),TEXT("返回运单"),[this](){DockPage(TEXT("orders"));},edit,!job&&bench<=0);
        else if(left>0&&(carry>0||picked<need))fly(TEXT("depot:stone"),TEXT("mine_surface"),TEXT("石脊矿港"),!job&&bench<=0);
    }
    if(I(earned,"paid")){
        Ruling(side,11);
        Row298(side,TEXT("本项目所得"),CR298(I(earned,"paid")),mint);
        Row298(side,TEXT("货栈余额"),CR298(I(rack,"pilot_balance")));
    }
    return true;
}
// Beside the bill on the order page: what this trip can do for the racks, or the place it already has.
void Prompt118(TSharedRef<SVerticalBox> detail){
    const auto work=M(WFLane::QuayBoard(),"baton"),offer=M(work,"haul"),load=Claim118(work,TEXT("haul"));
    const FString bill=Runtime->Game->Session.ContractId();
    if(Has(offer,"job")&&S(offer,"job")==bill){
        const int32 n=I(offer,"units");
        BenchAction(TEXT("order:baton"),FString::Printf(TEXT("原料架可留 %d U，另付 %d CR"),n,n*I(M(work,"rates"),"haul")),
            [this](){Open118();},!WFLane::QuayBusy());
    }else if(load&&S(load,"job")==bill&&S(load,"phase")==TEXT("open")){
        Deadline60(detail,TEXT("原料架留位"),I(load,"left"));
        BenchAction(TEXT("order:baton"),TEXT("原料架已留 ")+Units60(I(load,"units")-I(load,"done")),[this](){Open118();},!WFLane::QuayBusy());
    }
}
