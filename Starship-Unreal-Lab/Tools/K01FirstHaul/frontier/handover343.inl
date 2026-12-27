    // Physical receipt and freight payment are two independent ledgers.
    // A player can only give back control or a production reservation.
    void Manifest343(TSharedRef<SVerticalBox> pane,const Map& bill) {
        if(!Has(bill,"job"))return;
        const int whole=I(bill,"units"),wait=I(bill,"waiting"),way=I(bill,"moving"),
            posted=I(bill,"posted"),paid=I(bill,"settled");
        if(whole<=0||wait<0||way<0||posted<0||wait+way+posted!=whole||
            (paid!=0&&paid!=whole))return;
        const auto dim=WFBenchColor::Secondary,amber=WFBenchColor::Amber,mint=WFBenchColor::Good;
        const auto pending=Ink298(TEXT("91baca"));
        auto top=SNew(SHorizontalBox);
        top->AddSlot().FillWidth(1)[WatchLabel(S(bill,"job")+TEXT("     ")+Units60(whole),21,WFBenchColor::Text,true)];
        top->AddSlot().AutoWidth()[WatchLabel(TEXT("运费已结  ")+Units60(paid),19,paid?mint:dim)];
        pane->AddSlot().AutoHeight().Padding(0,13,0,6)[top];
        auto rail=SNew(SHorizontalBox),key=SNew(SHorizontalBox);
        const auto section=[this,rail,key,dim](const TCHAR* name,int value,FLinearColor hue){
            if(value>0)rail->AddSlot().FillWidth(float(value)).Padding(0,0,2,0)[GaugeRail(0,5,hue)];
            key->AddSlot().FillWidth(1.f)[WatchLabel(FString(name)+TEXT("  ")+
                (value<0?FString(TEXT("—")):Units60(value)),19,value>0?hue:dim)];
        };
        const bool missing=B(bill,"unsplit");
        section(TEXT("待取"),missing?-1:wait,pending);
        section(missing?TEXT("整单锁定"):TEXT("转运中"),way,amber);
        section(TEXT("已入库"),posted,mint);
        pane->AddSlot().AutoHeight()[rail];
        pane->AddSlot().AutoHeight().Padding(0,6,0,6)[key];
    }
    FString WatchReturn;
    static FString ReturnStamp298(const Map& Board,const Map& Seat,const FString& Id){
        if(!Board||!Has(Seat,"number"))return {};
        const auto bill=M(Seat,"handover");
        return Id+TEXT("#")+FString::FromInt(I(Seat,"number"))+TEXT("/")+
            FString::FromInt(I(Seat,"revision"))+TEXT("/")+S(Board,"port")+TEXT("/")+
            S(Seat,"job")+FString::Printf(TEXT("/%d/%d/%d"),I(Seat,"posted"),I(bill,"refund"),I(bill,"retained"));
    }
    // Show the net impact in this pilot's role, including a one-leg duty
    // that has already been paid. Closing a seat never erases a contract.
    void Cost343(TSharedRef<SVerticalBox> side,const Map& seat) {
        const auto bill=M(seat,"handover");
        const bool captain=B(seat,"master"),both=B(seat,"through"),work=S(seat,"phase")==TEXT("working");
        const int fee=I(seat,"fee"),cost=(both?2:1)*fee;
        const int kept=Has(bill,"retained")?I(bill,"retained"):
            (!work?0:both&&B(seat,"cleared")?cost:fee);
        const int back=Has(bill,"refund")?I(bill,"refund"):cost-kept;
        Row298(side,TEXT("运单保留"),Units60(I(seat,"units")));
        Row298(side,captain?TEXT("退回货栈"):TEXT("退给船长"),CR298(back),back?WFBenchColor::Good:WFBenchColor::Secondary);
        Row298(side,captain?TEXT("照付货管费"):TEXT("保留报酬"),CR298(kept));
        if(both&&work&&B(seat,"cleared"))Kicker(side,TEXT("尾款在入库后支付"));
    }
    TSharedRef<SWidget> WatchReturn298(const Map& Board,const Map& Slot,const FString& KeyId,
                                     const FString& Title,bool Enabled){
        const bool open=S(Slot,"phase")==TEXT("open"),paid=S(Slot,"phase")==TEXT("working");
        const auto Ticket=Make({{"kind",open?"cancel":"release"},{"port",Get(Board,"port")},
            {"number",I(Slot,"number")},{"revision",I(Slot,"revision")}});
        if(Has(M(Slot,"handover"),"posted"))Set(Ticket,"seenPosted",I(M(Slot,"handover"),"posted"));
        const auto Stamp=ReturnStamp298(Board,Slot,KeyId);
        const bool Confirm=WatchReturn==Stamp;
        const auto Press=[this,KeyId,Ticket,Stamp,Confirm](){
            const auto Live=WFLane::QuayBoard();
            if(!Live||WFLane::QuayBusy()||Runtime->Game->Session.ReadOnly||
               Stamp!=ReturnStamp298(Live,M(M(Live,"crew"),"active"),KeyId)){
                WatchReturn.Reset();Rebuild();return;
            }
            if(!Confirm)WatchReturn=Stamp;
            else if(WatchReturn==Stamp){WatchReturn.Reset();WFLane::QuaySubmit(Ticket);}
            Rebuild();
        };
        if(!Confirm)return BenchButton(KeyId,Title,Press,Enabled);
        const FString Action=B(Slot,"master")?
            (B(Slot,"cleared")?TEXT("接手 · 照付 "):TEXT("接手 · 退回 ")):
            (B(Slot,"cleared")?TEXT("交还 · 仍收 "):TEXT("交还 · 放弃 "));
        auto Pair=SNew(SHorizontalBox);
        Pair->AddSlot().AutoWidth().Padding(0,0,6,0)
            [BenchButton(KeyId+TEXT(":no"),TEXT("取消"),[this](){WatchReturn.Reset();Rebuild();})];
        const FString Label=!paid?TEXT("撤回 · 退 ")+CR298(I(Slot,"fee")*(B(Slot,"through")?2:1)):
            !B(Slot,"through")?(B(Slot,"master")?FString(TEXT("确认接手")):FString(TEXT("确认交还"))):
            Action+CR298(I(Slot,"fee"));
        const bool Forfeit=paid&&B(Slot,"through")&&!B(Slot,"master")&&!B(Slot,"cleared");
        const auto Yes=KeyId+TEXT(":yes");
        TSharedPtr<SWidget> Face;
        if(Forfeit)Face=DeskButtonFace(Yes,Label,EBenchControl::Action,false,false,19,
                                    Enabled?WFBenchColor::Loss:WFBenchColor::Disabled);
        Pair->AddSlot().AutoWidth()[BenchButton(Yes,Label,Press,Enabled,false,!Forfeit,
                                         false,EBenchControl::Action,19,true,Face)];
        return Pair;
    }
