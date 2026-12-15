"""Each trade, trailer and settlement is stated exactly where a decision uses it."""
def apply(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    def put(a,b):
        nonlocal s
        s=patch(s,a,b)
    # Look only at the matching ledger leg. A busy freight lift isn't a purchase.
    a=s.index('bool MarketTransfer(')
    b=s.index('auto Card=SNew(SVerticalBox);',a)
    put(s[a:b], s[a:b].replace('bool MarketTransfer(TSharedRef<SVerticalBox> Box){',
                             'Map ActiveMarketMove() const{').replace('return false;', 'return {};')+'''
        return Move;
    }
    void CartInterlock(bool Accept){
        auto Why=Dynamic([this,Accept](){
            const auto& C=Runtime->Game->Cargo;
            if(!C.Busy())return FString();
            if(C.Waiting)return FString(TEXT("请让开货梯和通道"));
            return FString(Accept?TEXT("搬运车归位后可接单"):TEXT("搬运车归位后可交易"));
        },18);
        Why->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){
            return FSlateColor((Runtime->Game->Cargo.Waiting||(DockRefusal && !Refusal.IsEmpty() &&
               FPlatformTime::Seconds()<RefusalUntil))?WFBenchColor::Amber:WFBenchColor::Secondary);
        }));
        BenchActions->AddSlot().AutoHeight().Padding(3,6,0,8)[Why];
    }
    bool MarketTransfer(TSharedRef<SVerticalBox> Box,bool InReceipt=false){
        const auto Move=ActiveMarketMove();
        if(!Move)return false;
        const bool Buying=S(Move,"kind")==TEXT("buy");
        ''')
    a=s.index('const auto Head=FString::Printf(TEXT("%s %d U')
    b=s.index('Box->AddSlot().AutoHeight().Padding(0,12,0,5)[Card];',a)
    put(s[a:b],'''const auto ItemName=WFEconomy::GoodName(S(Move,"good"));
        if(!InReceipt)Labels->AddSlot().FillWidth(1)[WatchLabel(ItemName,19,WFBenchColor::Text)];
        auto MotionLabel=Dynamic([this](){return TruckStatus(Runtime->Game->Cargo);},19);
        MotionLabel->SetColorAndOpacity(FSlateColor(WFBenchColor::Amber));
        Labels->AddSlot().AutoWidth()[MotionLabel];
        Card->AddSlot().AutoHeight()[Labels];
        // Compute this lot only. Previous cargo may already be on board.
        const int Qty=I(Move,"qty");
        auto Places=Dynamic([this,Qty,Buying](){
            const auto& Truck=Runtime->Game->Cargo;
            const int Waiting=FMath::Clamp(Truck.PendingUnits(),0,Qty);
            const int Carried=FMath::Clamp(OnTruck(Truck),0,Waiting);
            TArray<FString> Where;
            auto Place=[&](const TCHAR* Caption,int Amount){
                if(Amount>0)Where.Add(FString::Printf(TEXT("%s  %d U"),Caption,Amount));
            };
            Place(Buying?TEXT("待取"):TEXT("待卸"),Waiting-Carried);
            Place(TEXT("车上"),Carried);
            Place(Buying?TEXT("已装船"):TEXT("已入库"),Qty-Waiting);
            return FString::Join(Where,TEXT("      "));
        },22);
        Card->AddSlot().AutoHeight().Padding(0,6,0,5)[Places];
        Ruling(Card,8.f);
        ''')
    put('Line(ListBox,TEXT("交易"),30);Row298(ListBox,TEXT("货品"),TEXT("持货"));',
        '''const auto Moving=ActiveMarketMove();
        Line(ListBox,TEXT("交易"),30);Row298(ListBox,TEXT("货品"),TEXT("持货"));''')
    put('DataRow(WFEconomy::GoodName(Good),FString::Printf(TEXT("%d U"),Held),',
        '''DataRow(WFEconomy::GoodName(Good),Moving&&S(Moving,"good")==Good?
               FString(TEXT("—")):FString::Printf(TEXT("%d U"),Held),''')
    put('Details->AddSlot().AutoHeight().Padding(0,4)[Motion->Bind(Cue::Saved,Label(TEXT("已成交"),24))];','')
    put('Row298(Details,TEXT("持货"),FString::Printf(TEXT("%d U"),Held));','')
    put('QuantityRow(Details,WFEconomy::Capacity(E));','if(!Moving)QuantityRow(Details,WFEconomy::Capacity(E));')
    put('if(Trade.Phase==Phase::Receipt&&G.Cargo.Busy())MarketTransfer(Details);',
        '''if(Moving)MarketTransfer(Details,S(Moving,"good")==Good);''')
    put('if(Trade.Phase==Phase::Quote){','if(Moving)CartInterlock(false);\n        if(Trade.Phase==Phase::Quote){')
    put('Row298(Details,TEXT("已售"),FString::Printf(TEXT("%d U"),I(Sold,"qty")));',
        'if(!Moving)Row298(Details,TEXT("已售"),FString::Printf(TEXT("%d U"),I(Sold,"qty")));')
    put('CR298(Profit),Profit<0?WFBenchColor::Loss:WFBenchColor::Good,true);}',
        'FString::Printf(TEXT("%+d CR"),Profit),Profit<0?WFBenchColor::Loss:WFBenchColor::Good,true);}')
    put('TEXT("顺带矿料   4 U")','TEXT("矿料   4 U")')
    put('TEXT("自营矿料   %d U      成本 %d CR")','TEXT("矿料   %d U      成本 %d CR")')
    put('TEXT("另占 %d U")','TEXT("其他货物 %d U")')
    put('Receiver.IsEmpty()?FString():FString(TEXT("收货方"))','Receiver.IsEmpty()?FString(TEXT("送往")):FString(TEXT("收货方"))')
    put('if(Browsing)CargoAtMarket(Mid,Q);','const bool HasManifest=Browsing&&CargoAtMarket(Mid,Q);')
    put('int Capacity,bool Away,bool ShowTemp){','int Capacity,bool Away,bool ShowTemp,bool Listed=false){')
    put('if(Used>0)Sheet->AddSlot()', '''int Elsewhere=Used;
        if(Listed){
            const auto Leg=ActiveMarketMove();
            const auto Inventory=M(M(Runtime->Game->Session.Data(),"economy"),"hold");
            const int Shown=Leg?(S(Leg,"kind")==TEXT("buy")?I(Leg,"qty"):0):I(M(Inventory,"ore"),"units");
            Elsewhere=FMath::Max(0,Used-Shown);
        }
        if(Elsewhere>0)Sheet->AddSlot()''')
    put('TEXT("其他货物 %d U"),Used','TEXT("其他货物 %d U"),Elsewhere')
    put('ExpectedHold(Detail,Q,WFEconomy::Capacity(E),AwayOrders,!LocalSheet);','ExpectedHold(Detail,Q,WFEconomy::Capacity(E),AwayOrders,!LocalSheet,HasManifest);')
    put('BenchAction(TEXT("act:accept"),OrderStepLabel','if(HasManifest&&G.Cargo.Busy())CartInterlock(true);\n        BenchAction(TEXT("act:accept"),OrderStepLabel')
    put('if(Bench==EBench::Work&&!RepairSection&&UI.Docked&&Runtime.IsValid()&&Runtime->Game&&Runtime->Game->Cargo.Busy()&&!DockRefusal)',
        '''if(Bench==EBench::Dock&&DockRefusal&&UI.Docked&&Runtime.IsValid()&&Runtime->Game&&
            (DockSection==TEXT("market")||(DockSection==TEXT("orders")&&!AwayOrders))&&
            ActiveMarketMove())return EVisibility::Collapsed;
            if(Bench==EBench::Work&&!RepairSection&&UI.Docked&&Runtime.IsValid()&&Runtime->Game&&Runtime->Game->Cargo.Busy()&&!DockRefusal)''')

    # One itemised bill beside the cash window. Reuse the accounting check.
    put('Line(Right,TEXT("资金流水"),30);','')
    a=s.index('TArray<FString> Lines;',s.index('const auto Bill=M(D,"receipt");',s.index('void Ledger298')))
    b=s.index('const auto Economy=M(D,"economy");',a)
    put(s[a:b],'''Line(Right,S(Bill,"id")+TEXT("  结算单"),22);
            Ruling(Right,10.f);
            Row298(Right,TEXT("报酬"),CR298(I(Bill,"gross")),WFBenchColor::Text,true);
            if(I(Bill,"completion_bonus")>0)Row298(Right,TEXT("履约奖励"),CR298(I(Bill,"completion_bonus")),WFBenchColor::Good,true);
            const auto Charge=[&](const char* Key,const TCHAR* Label){
                if(I(Bill,Key)>0)Row298(Right,Label,CR298(-I(Bill,Key)),WFBenchColor::Secondary,true);
            };
            Charge("service",TEXT("服务费"));Charge("parts",TEXT("泵芯"));Charge("fuel",TEXT("燃料"));Charge("loss",TEXT("货损"));
            if(!JustPaid||I(Window,"freightNet")!=I(Bill,"net"))Row298(Right,TEXT("实收"),CR298(I(Bill,"net")),WFBenchColor::Good,true);
            Ruling(Right,14.f);
        }
        ''')
    put('TEXT("当前在船成本")','TEXT("持货成本")')
    write(f,s)
    f='WayfarerClientHUD.cpp'
    s=read(f)
    i=s.index('((LastMessage==TEXT("委托已接取，可一键装货。")')
    a=s[s.rindex('if(Bench==EBench::Dock',0,i):i+2]
    write(f,patch(s,a,'''if(Bench==EBench::Dock&&DockSection==TEXT("orders")&&!AwayOrders&&
                TradePanel.Completed&&!TradePanel.LastOutcomeMessage.IsEmpty()&&
                LastMessage==TradePanel.LastOutcomeMessage&&ActiveMarketMove())return {};
            '''+a))
