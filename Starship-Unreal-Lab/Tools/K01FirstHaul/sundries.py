"""Trim duplicate desk text while keeping every decision, charge and exception."""
def apply(read,write,unit,patch,version):
    # The price for a rejected quote must come from the same producer as a
    # payable one. Only the response changes; a declined quote remains invalid.
    f='WayfarerEconomy.cpp'
    old='if(I(D,"credits")<Price)return Reject("改装余额不足。");'
    write(f,patch(read(f),old,'''if(I(D,"credits")<Price){
        auto Declined=Reject("改装余额不足。");
        Set(Declined,"price",Price);
        return Declined;
    }'''))
    f='WayfarerWorkbench298.inl'
    s=read(f)
    def put(a,b):
        nonlocal s
        s=patch(s,a,b)
    def between(start,end,b):
        i=s.index(start);j=s.index(end,i+len(start))
        put(s[i:j],b)
    # Balance always occupies the same part of the rail on these pages.
    put('if(DockSection==TEXT("orders")||DockSection==TEXT("ledger"))BalanceStub(Left);',
        'if(In(DockSection,{"orders","ledger","market","upgrades","supply","crew"}))BalanceStub(Left);')
    between('ListBox->AddSlot().FillHeight(1)[SNew(SSpacer)];','const FString Good=Good298;', '')
    put('Line(ListBox,TEXT("交易"),30);Row298(ListBox,TEXT("货品"),TEXT("持货"));',
        'Row298(ListBox,TEXT("货品"),TEXT("持货"));')
    between('auto Content=SNew(SBox).Padding(FMargin(14,7))[DataRow(WFEconomy::GoodName(Good),Moving',
            'auto Select=SNew(SButton)', '''const bool InTransit=Moving&&S(Moving,"good")==Good;
            const bool Purchase=InTransit&&S(Moving,"kind")==TEXT("buy");
            const int Previous=Purchase?Held-I(Moving,"qty"):Held;
            const FString Book=InTransit&&Previous==0?FString(Purchase?TEXT("已购"):TEXT("已售")):
                (InTransit?FString(Purchase?TEXT("共 "):TEXT("余 ")):FString())+FString::Printf(TEXT("%d U"),Held);
            auto Content=SNew(SBox).Padding(FMargin(14,7))[DataRow(WFEconomy::GoodName(Good),Book,WFBenchColor::Text,true)];
            ''')
    # When another line already identifies the goods, give their segments
    # a key, not a second summary. The total still covers earlier cargo.
    between('int Elsewhere=Used;', '\n}\nvoid AccountTotal(', '''if(Used>0){
            auto Key=SNew(SHorizontalBox);
            Key->AddSlot().AutoWidth().VAlign(VAlign_Center)[GaugeRail(15,9,Ink298(TEXT("a0b5c1")))];
            FString Existing=FString::Printf(TEXT("其他货物 %d U"),Used);
            if(Listed){
                const auto Leg=ActiveMarketMove();
                const auto Inventory=M(M(Runtime->Game->Session.Data(),"economy"),"hold");
                const int Shown=Leg?(S(Leg,"kind")==TEXT("buy")?I(Leg,"qty"):0):I(M(Inventory,"ore"),"units");
                if(Shown==Used)Existing=TEXT("已占用");
            }
            Key->AddSlot().AutoWidth().Padding(8,0,0,0)[WatchLabel(Existing,17,WFBenchColor::Secondary)];
            Sheet->AddSlot().AutoHeight()[Key];
        }''')
    # Show what was just booked at its own cost, without reordering the
    # manifest two times when the forks withdraw and park.
    put('if(!InReceipt)Labels->AddSlot().FillWidth(1)[WatchLabel(ItemName,19,WFBenchColor::Text)];',
        '''if(!InReceipt){
            const auto Cost=Buying?FString::Printf(TEXT("      成本 %d CR"),-I(Move,"delta")):FString();
            Labels->AddSlot().FillWidth(1)[WatchLabel(ItemName+Cost,19,WFBenchColor::Text)];
        }''')
    between('const int Total=I(Sale,"total"),Margin=I(Sale,"profit");','TradeLine->AddSlot().FillWidth(1).VAlign(VAlign_Center)[Words];',
        '''const int Total=I(Sale,"total"),Margin=I(Sale,"profit");
        auto Card=SNew(SVerticalBox);
        auto TradeLine=SNew(SHorizontalBox);
        auto Words=SNew(SVerticalBox);
        Words->AddSlot().AutoHeight()[WatchLabel(FString::Printf(
            TEXT("矿料      成本 %d CR"),I(Ore,"cost")),19,WFBenchColor::Text)];
        Words->AddSlot().AutoHeight().Padding(0,6,0,5)[WatchLabel(FString::Printf(TEXT("已装船  %d U"),Count),22,WFBenchColor::Text)];
        if(Stop==TEXT("haven")){
            Words->AddSlot().AutoHeight().Padding(0,5,0,0)[WatchLabel(FString::Printf(
                TEXT("本站收购 %d CR    差价 %+d CR"),Total,Margin),18,
                Margin>0?WFBenchColor::Good:Margin<0?WFBenchColor::Loss:WFBenchColor::Secondary)];
        }
        ''')
    put('Card->AddSlot().AutoHeight()[TradeLine];\n    Box->AddSlot().AutoHeight()[Card];',
        '''Card->AddSlot().AutoHeight()[TradeLine];
        Ruling(Card,8.f);
        Box->AddSlot().AutoHeight().Padding(0,12,0,5)[Card];''')
    # The route list owns the destination label. Use the photo as a key
    # for the detail panel when we know no specific consignee.
    put('Title->AddSlot().AutoHeight().Padding(0,0,0,8)[WatchLabel(Caption,16,',
        'if(!Caption.IsEmpty())Title->AddSlot().AutoHeight().Padding(0,0,0,8)[WatchLabel(Caption,16,')
    put('Receiver.IsEmpty()?FString(TEXT("送往")):FString(TEXT("收货方"))','Receiver.IsEmpty()?FString():FString(TEXT("收货方"))')
    put('[SNew(SBox).Visibility(Caption.IsEmpty()?EVisibility::Collapsed:EVisibility::HitTestInvisible)[Title]]','[Title]')

    # Actual spare stock and each eligible purchase are distinct.
    put('Line(Mid,TEXT("随船备件"),30);','Line(Mid,TEXT("随船备件"),26);')
    put('Row298(Mid,TEXT("备件柜"),','Row298(Mid,TEXT("抢修包"),')
    put('Line(Detail,TEXT("抢修包"),30);','Line(Detail,TEXT("本港单价"),26);')
    put('if(Has(Offer,"price"))Row298(Detail,TEXT("单价"),','if(Has(Offer,"price"))Row298(Detail,TEXT("抢修包"),')
    put('BenchAction(TEXT("supply:buy-kit"),TEXT("购买 1 件")','BenchAction(TEXT("supply:buy-kit"),TEXT("购买 1 件抢修包")')
    put('Line(Detail,TEXT("冷链泵芯"),24);','Ruling(Detail,10.f);')
    put('if(Has(Pump,"price"))Row298(Detail,TEXT("单价"),','if(Has(Pump,"price"))Row298(Detail,TEXT("冷链泵芯"),')
    put('if(!SupplyError.IsEmpty())Line(Detail,SupplyError);','if(!SupplyError.IsEmpty())Line(Detail,SupplyError,18);')
    put('if(!PumpSupplyError.IsEmpty())Line(Detail,PumpSupplyError);','if(!PumpSupplyError.IsEmpty())Line(Detail,PumpSupplyError,18);')
    # Shown once at the point of action; don't make the user read the exact
    # same message twice after a change in eligibility.
    put('else if(!B(Pump,"ok"))Line(Detail,S(Pump,"message"));',
        '''else if(!B(Pump,"ok")&&(Has(Pump,"price")||B(Offer,"ok")||!SupplyError.IsEmpty()||S(Pump,"message")!=S(Offer,"message")))
            Line(Detail,S(Pump,"message"),18);''')
    put('else if(!B(Offer,"ok"))Line(Detail,S(Offer,"message"));\n        BenchAction(TEXT("supply:buy-kit")',
        '''else if(!B(Offer,"ok"))Line(Detail,Has(Offer,"price")&&I(Offer,"price")>I(G.Session.Data(),"credits")?
            FString::Printf(TEXT("还缺 %d CR"),I(Offer,"price")-I(G.Session.Data(),"credits")):S(Offer,"message"),18);
    BenchAction(TEXT("supply:buy-kit")''')
    put('Line(Detail,S(Pump,"message"),18);',
        '''Line(Detail,Has(Pump,"price")&&I(Pump,"price")>I(G.Session.Data(),"credits")?
            FString::Printf(TEXT("还缺 %d CR"),I(Pump,"price")-I(G.Session.Data(),"credits")):S(Pump,"message"),18);''')
    # The repair choice is the status control. Cost, reservations and
    # permission stay visible. Don't describe the selected tab underneath it.
    between('Line(Mid,TEXT("船员"),30);','auto Act=[&](const FString& Id,const FString& Caption,bool Primary=false)',
        '''Row298(Mid,TEXT("轮机员"),Hired?TEXT("在岗"):TEXT("空缺"));
    Row298(Mid,TEXT("每航程工资"),CR298(WFEngineer::Wage),WFBenchColor::Text,true);
    Line(Detail,TEXT("冷链维修"),26);
    ''')
    put('Row298(Detail,TEXT("本航程已预留")','Row298(Mid,TEXT("本航程已预留")')
    put('Row298(Detail,TEXT("维修"),B(C,"assist")?TEXT("轮机员负责"):TEXT("由你接管"));','')
    put('TEXT("材料"),B(C,"parts")?TEXT("已授权"):TEXT("未授权")','TEXT("更换泵芯"),B(C,"parts")?TEXT("已授权"):TEXT("未授权")')
    put('if(!Hired){Act(TEXT("hire"),TEXT("雇佣轮机员"),true);return;}',
        '''if(!Hired){
        if(G.Flight.State.Dock!=TEXT("haven"))Line(BenchActions.ToSharedRef(),TEXT("到启明港签约"),18);
        else if(B(M(D,"voyage"),"legacy"))Line(BenchActions.ToSharedRef(),TEXT("本趟结束后可签约"),18);
        else if(G.Cargo.Busy())Line(BenchActions.ToSharedRef(),TEXT("搬运车归位后可签约"),18);
        Act(TEXT("hire"),TEXT("雇佣轮机员"),true);return;
    }''')
    # Avoid the zero-gain comparison at the last grade. Keep a genuine
    # choice, then a separate confirmation for spending credits.
    put('Line(Mid,TEXT("升级"),30);','Row298(Mid,TEXT("改装项目"),TEXT("等级"));')
    put('Line(Detail,Name(Refit),30);','')
    put('Line(Detail,Cold?TEXT("冷链运输"):TEXT("通用货运"),30);','')
    put('if(Refit==TEXT("hold"))Row298(Detail,TEXT("容量"),FString::Printf(TEXT("%d → %d U"),WFEconomy::Capacity(E),WFEconomy::Capacity(E)+(Level<2?4:0)));',
        '''if(Refit==TEXT("hold"))Row298(Detail,TEXT("容量"),Level<2?
        FString::Printf(TEXT("%d → %d U"),WFEconomy::Capacity(E),WFEconomy::Capacity(E)+4):
        FString::Printf(TEXT("%d U"),WFEconomy::Capacity(E)));''')
    between('if(B(Offer,"ok")){\n            Row298(Detail,TEXT("价格"),CR298(I(Offer,"price")),WFBenchColor::Text,true);',
            'BenchAction(TEXT("upgrade:confirm"),!CanRetryDockOrder()?TEXT("确认安装")',
        '''const bool Check=UpgradeQuote&&B(UpgradeQuote,"ok")&&S(UpgradeQuote,"key")==Refit;
    if(B(Offer,"ok")){
        Row298(Detail,TEXT("价格"),CR298(I(Offer,"price")),WFBenchColor::Text,true);
        if(Check){
            Ruling(Detail,11.f);
            Row298(Detail,TEXT("安装后余额"),CR298(I(D,"credits")-I(Offer,"price")),WFBenchColor::Text,true);
        }
    }else if(Has(Offer,"price")&&I(Offer,"price")>I(D,"credits")){
        Row298(Detail,TEXT("价格"),CR298(I(Offer,"price")),WFBenchColor::Text,true);
        Line(BenchActions.ToSharedRef(),FString::Printf(TEXT("还缺 %d CR"),I(Offer,"price")-I(D,"credits")),18);
    }else{
        const auto Note=S(Offer,"message");
        Line(BenchActions.ToSharedRef(),Note,18);
    }
    if(Check){
        ''')
    put('else BenchAction(TEXT("upgrade:quote:")+Refit,TEXT("查看价格"),',
        'else if(Level<2)BenchAction(TEXT("upgrade:quote:")+Refit,TEXT("核对报价"),')
    write(f,s)
