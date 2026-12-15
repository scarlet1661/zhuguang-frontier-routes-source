"""One surface owns one decision. Keep journal entries and game notifications intact."""

def apply(read,write,unit,patch,version):
    f="WayfarerClientHUD.cpp"
    s=read(f)
    # A seat has an actual local 'E' target. In a stable ship, the task
    # pointer should not send somebody working aft back into that seat.
    a='if(Person&&!G.Seated&&!G.External&&Runtime->InteractionTarget()==TEXT("seat")&&'
    s=patch(s,a,'if(Person&&!G.Seated&&!G.External&&(G.Aboard()||Runtime->InteractionTarget()==TEXT("seat"))&&')
    a='return (BenchAvailable()&&!ExtraServices)||(CompactFlight()&&!Runtime->Game->External&&NextLine().IsEmpty())?'
    s=patch(s,a,'''const auto& Ship=*Runtime->Game;
            const bool Alongside=!Ship.Seated&&!Ship.External&&Ship.Aboard()&&!Ship.Flight.State.Dock.IsEmpty()&&
                Ship.Session.Stage()==TEXT("available")&&!Ship.Session.ReadOnly&&!Ship.Flight.SaveFailed&&
                !Ship.ExitSaveFailed&&!Ship.Cargo.Busy()&&UI.Alert.IsEmpty();
            return (BenchAvailable()&&!ExtraServices)||((Alongside||(CompactFlight()&&!Ship.External))&&NextLine().IsEmpty())?''')
    # On resume the old transient folds a snapshot of the current task into
    # a second status. Never swallow a backup recovery, fault or repair event.
    a='DisplayToast=WFUI226::ShortText(WFUI225::Toast(G));ToastUntil=FPlatformTime::Seconds()+3;'
    s=patch(s,a,'''
            const bool OrdinaryResume=G.InterfaceNoticeId==TEXT("notice.loaded")&&
                G.InterfaceNoticeOriginal==G.Message&&!G.Session.ReadOnly&&!G.Flight.SaveFailed&&!G.ExitSaveFailed;
            DisplayToast=OrdinaryResume?FString():WFUI226::ShortText(WFUI225::Toast(G));
            ToastUntil=FPlatformTime::Seconds()+3;''')
    write(f,s)
    f="WayfarerWorkbench298.inl"
    s=read(f)
    def section(s,start,end,replacement):
        left=s.index(start)
        right=s.index(end,left)
        return patch(s,s[left:right],replacement)
    # In-stock merchandise and a possible future purchase are different.
    # The bid, cost and ship impact belong to the working quote.
    s=section(s,'auto Footer=SNew(SVerticalBox);\n    auto Ticket=SNew(SHorizontalBox);',
        'Link->AddSlot().AutoWidth()[BenchButton(TEXT("order:ore-offer")','''auto Link=SNew(SHorizontalBox);
        Link->AddSlot().AutoWidth().VAlign(VAlign_Center)
            [WatchLabel(TEXT("顺带矿料   4 U"),19,WFBenchColor::Text)];
        Link->AddSlot().FillWidth(1).Padding(18,0).VAlign(VAlign_Center)
            [WatchLabel(FString::Printf(TEXT("预计差价   +%d CR"),I(Price,"profit")),18,WFBenchColor::Good)];
        ''')
    s=patch(s,'''Footer->AddSlot().AutoHeight()[Link];
    Box->AddSlot().FillHeight(1).VAlign(VAlign_Bottom)[Footer];''',
        '''Box->AddSlot().FillHeight(1).VAlign(VAlign_Bottom)[Link];''')
    s=patch(s,'TEXT("已装船，单上余舱已扣除这批货。")','TEXT("已装船")')
    s=patch(s,'PreviewOnly?.300f:.341f','.300f')
    s=patch(s,'if(PreviewOnly)\n        Row->AddSlot().FillWidth(.11f)','Row->AddSlot().FillWidth(.11f)')
    s=patch(s,'!LocalSheet||Observing||ForFarm);','!LocalSheet);')
    s=patch(s,'else ChartWindow(Detail,S(Q,"destination"),TEXT("运输条件"),false,B(Q,"cold")?TEXT("冷藏"):TEXT("常温"));','')
    # Stock goes on the ledger, cumulative quantities don't belong under bids.
    s=section(s,'if(AtBoard && HomeDesk==TEXT("relay") && Has(E,"dispatch")){',
                'if(Selected==TEXT("relief")&&AtLift','')
    s=patch(s,'LedgerHistory(Right);',r'''const auto Economy=M(D,"economy");
        if(Runtime->Game->Session.Dock()==TEXT("relay")&&Has(Economy,"dispatch")){
            const auto Origin=M(M(Economy,"dispatch"),"observe");
            if(Has(Origin,"own")&&Has(Origin,"feeder")){
                Ruling(Mid,14.f);
                Row298(Mid,TEXT("观测组补给"),FString::Printf(TEXT("可用 %d 班"),WFEconomy::WatchShifts(Economy)));
                Row298(Mid,TEXT("累计入库"),FString::Printf(TEXT("本船 %d U     支线船 %d U"),I(Origin,"own"),I(Origin,"feeder")));
            }
        }
        LedgerHistory(Right);''')
    s=patch(s,'if(Browsing && !AwayOrders && Preview!=TEXT("meadow_return") && Preview!=TEXT("greenhouse"))',
                'if(Browsing && !AwayOrders && G.Session.Dock()==TEXT("meadow") && Preview!=TEXT("meadow_return") && Preview!=TEXT("greenhouse"))')
    write(f,s)
    f="WayfarerCabinPresentation.cpp"
    marker='for(const auto& Sign:WFFreightArt::Signs()){'
    write(f,patch(read(f),marker,marker+'''
        // No face remains under these six retired labels. Suppress the
        // corresponding dynamic text as well as the sign's mesh replacement.
        if(FString(Sign.Name).StartsWith(TEXT("SIGN_PWR_"))){
            if(!Actors.Contains(Sign.Hidden))return false;
            HiddenLabels.Add(Sign.Hidden);
            continue;
        }'''))
