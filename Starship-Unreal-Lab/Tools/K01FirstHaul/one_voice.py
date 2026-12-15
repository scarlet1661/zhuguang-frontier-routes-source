"""Give each decision one readout. Retain the journal, cold-chain warnings,
nonlocal routes, price details, failure messages and every action handler.
"""
def apply(read,write,unit,patch,version):
    def section(s,first,stop,new):
        p=s.index(first)
        q=s.index(stop,p+len(first))
        return s[:p]+new+s[q:]

    f='WayfarerTitle316.inl'
    s=patch(read(f),'TEXT("驾驶座   /   等待接管")','TEXT("驾驶座")')
    s=patch(s,'if(Status.IsEmpty())Status=TEXT("等待接管");\n        Legend(4,430,863,','if(!Status.IsEmpty())Legend(4,430,863,')
    write(f,s)
    f='WayfarerNavigation580.inl'
    s=read(f)
    s=patch(s,'if(Target==S(D,"dockedId"))Sub=TEXT("当前停靠");\n        else if(B(Preview,"valid"))','if(Target!=S(D,"dockedId")&&B(Preview,"valid"))')
    s=section(s,'        if(HasPortBoard()&&UI.Units==0&&!Pending&&Target!=S(D,"dockedId"))','        FString Reason=S(D,"feedback");','')
    s=patch(s,'Indication=TEXT("送往")+WFEconomy::PortName(S(Offer,"destination"));','Indication=WFEconomy::PortName(S(Offer,"destination"));')
    s=patch(s,'Indication=TEXT("送往")+Port;','Indication=Port;')
    s=patch(s,'TEXT("空船启航 · C"):TEXT("启航 · C")','TEXT("空船启航   C"):TEXT("启航   C")')
    write(f,s)
    f='WayfarerStarMap581.inl'
    s=patch(read(f),'Camera->Focus.IsEmpty()?TEXT("星系总览"):TEXT("‹ 星系总览")','Camera->Focus.IsEmpty()?TEXT(""):TEXT("‹ 星系总览")')
    s=patch(s,'Text({855,698},TEXT("图标放大"),Muted);','')
    write(f,s)

    # Keep stock and billing authoritative. Do not report a shortage again
    # after signing, nor imply goods are in the warehouse before receipt.
    f='WayfarerEconomy.h'
    sig='WAYFARERRUNTIME_API FString PortWatch('
    write(f,patch(read(f),sig,'WAYFARERRUNTIME_API int WatchShifts(const Map& E);\n'+sig))
    f='WayfarerEconomy.cpp'
    sig='FString PortWatch(const Map& D,'
    write(f,patch(read(f),sig,'int WatchShifts(const Map& E){return Dispatch::shifts(E);}\n'+sig))
    f='WayfarerWorkbench298.inl'
    s=read(f)
    s=section(s,'            if(Selected==TEXT("relief")&&!Has(M(Live,"economy"),"dispatch"))','            return WFEconomy::PortWatch(Live,Selected,','''            if(Selected==TEXT("relief")){
                const auto Account=M(Live,"economy");
                if(Runtime->Game->Cargo.PendingUnits()>0)return FString(TEXT("观测组已签收"));
                const auto Book=M(Account,"dispatch");
                const auto Id=S(M(Live,"receipt"),"id");
                if(!Id.IsEmpty()&&S(M(Book,"last"),"id")==Id){
                    const int Shifts=WFEconomy::WatchShifts(Account);
                    return FString::Printf(TEXT("观测组的补给够用 %d 班。"),Shifts);
                }
                return FString(TEXT("观测组已签收"));
            }
            if(Selected==TEXT("greenhouse")&&Runtime->Game->Cargo.PendingUnits()>0)
                return FString(TEXT("合作社已签收"));
''')
    # A branch without the market ledger is a legitimate older save.
    s=section(s,'    FString Need=Relief?','    auto TextLine=', '''    const int Left=WFEconomy::WatchShifts(E);
    const FString Need=!Relief?FString(TEXT("三号温室等待换泵")):Left>0?
        FString::Printf(TEXT("补给还够 %d 班"),Left):FString(TEXT("补给已用完"));
''')
    s=patch(s,'const FString& Caption,bool Wide=false){','const FString& Caption,bool Wide=false,const FString& Subject=FString()){')
    s=patch(s,'WatchLabel(WFEconomy::PortName(Place),Size,','WatchLabel(Subject.IsEmpty()?WFEconomy::PortName(Place):Subject,Subject.Len()>6?26:Size,')
    s=section(s,'        if(Browsing)ChartWindow(Detail,S(Q,"destination")','        Ruling(Detail,7.f);','''        const bool LocalSheet=Browsing&&!AwayOrders;
        const bool PairedOffer=Twinned&&(Preview==TEXT("relief")||Preview==TEXT("greenhouse"));
        const bool Observing=Preview==TEXT("relief")&&S(Q,"destination")==TEXT("relay");
        const bool ForFarm=Preview==TEXT("greenhouse")&&S(Q,"destination")==TEXT("meadow");
        if(LocalSheet){
            const FString Receiver=Observing?TEXT("观测值班组"):ForFarm?TEXT("麦穗农业合作社"):TEXT("");
            if(!Receiver.IsEmpty())ChartWindow(Detail,S(Q,"destination"),TEXT("收货方"),false,Receiver);
            else ChartWindow(Detail,S(Q,"destination"),TEXT("运输条件"),false,B(Q,"cold")?TEXT("冷藏"):TEXT("常温"));
        }else if(Browsing)ChartWindow(Detail,S(Q,"destination"),TEXT("送往"));
        else Line(Detail,Continuing?TEXT("中途停靠"):B(Q,"settled")?TEXT("结算"):TEXT("运费"),28);
        const bool Context=PairedOffer||((Browsing||(!Observing&&Preview!=TEXT("bulk")))&&PortStory(Detail,Preview));
        if(Observing&&PairedOffer)
            Line(Detail,TEXT("净水、食品、药包各 4 U"),19);
''')
    s=patch(s,'const Map& Q,int Capacity,bool Away){','const Map& Q,int Capacity,bool Away,bool ShowTemp){')
    s=patch(s,'    Head->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(B(Q,"cold")?', '    if(ShowTemp)Head->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(B(Q,"cold")?')
    s=patch(s,'    Head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(16,0)[WatchLabel(FString::Printf(TEXT("%d U"),Units)','    if(Away)Head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(16,0)[WatchLabel(FString::Printf(TEXT("%d U"),Units)')
    s=patch(s,'ExpectedHold(Detail,Q,WFEconomy::Capacity(E),AwayOrders);','ExpectedHold(Detail,Q,WFEconomy::Capacity(E),AwayOrders,!LocalSheet||Observing||ForFarm);')
    s=patch(s,'            Row298(Detail,TEXT("航线风险"),','            if(!LocalSheet||!B(Q,"acceptable"))Row298(Detail,TEXT("航线风险"),')
    s=patch(s,'        AccountTotal(Detail,B(Q,"settled")?', '''        if(LocalSheet&&Has(Bill,"gross")&&Has(Bill,"service")&&
                (B(Q,"acceptable")||Preview!=TEXT("meadow_return"))){
            Ruling(Detail,13.f);
            Row298(Detail,TEXT("报酬"),CR298(I(Bill,"gross")),WFBenchColor::Text,true);
            Row298(Detail,TEXT("服务费"),CR298(-I(Bill,"service")),WFBenchColor::Secondary,true);
        }else AccountTotal(Detail,B(Q,"settled")?''')
    s=patch(s,'if(Need)Row298(Detail,TEXT("余舱还缺")','if(Need&&!LocalSheet)Row298(Detail,TEXT("余舱还缺")')
    s=patch(s,'Header?TEXT("净额 CR")','Header?TEXT("净收入 CR")')
    s=patch(s,'TEXT("已接单  ·  待装货")','TEXT("待装货")')
    s=patch(s,'Line(Detail,TEXT("货物仍在船上，未交付"),22);','')
    s=patch(s,'if(!Browsing)Line(Mid,Continuing?TEXT("在途委托"):TEXT("本趟委托"),30);','')
    s=patch(s,'TEXT("预览   ·   尚未接单")','TEXT("未接单")')
    s=patch(s,'ChartWindow(Body,Place,TEXT("送往"),true);',
             'ChartWindow(Body,Place,TEXT("运输条件"),true,B(Active,"cold")?TEXT("冷藏"):TEXT("常温"));')
    s=patch(s,'Foot->AddSlot().FillWidth(1.f)[WatchLabel(B(Active,"cold")?TEXT("冷藏"):TEXT("常温"),19,WFBenchColor::Secondary)];','')
    # The deck view already shows the physical count and exact location.
    # Keep the separate entries for loading reservation and dock receipt.
    s=patch(s,'        Line(Mid,TEXT("货舱"),30);BayView298(Mid);','        BayView298(Mid);')
    s=section(s,'    Line(Right,SplitBill?', '        if(WFCold::HasCargo(G.Session.Data())', '''    if(SplitBill)Line(Right,Cargo.Busy()?TEXT("自营货物"):TEXT("运费与交易"),24);
''')
    s=patch(s,'            return FString::Printf(TEXT("在船   %d / %d U"),Units,UI.Capacity);',
                '''            if(C.Busy())return FString::Printf(TEXT("舱容   %d U"),UI.Capacity);
            return FString::Printf(TEXT("在船   %d / %d U"),Units,UI.Capacity);''')
    s=patch(s,'        if(Cargo.Busy()||(!SplitBill&&Cargo.ReceivedThisBatch()>0))ParcelGauge(Right);',
                '''        if(Cargo.Busy())ParcelGauge(Right);
        else if(!SplitBill&&Cargo.ReceivedThisBatch()>0)
            Row298(Right,TEXT("已入库"),FString::Printf(TEXT("%d U"),Cargo.ReceivedThisBatch()));''')
    s=patch(s,'        Row298(Right,S(Bound,"name"),FString::Printf(TEXT("%d U"),I(Bound,"units")));',
           '        if(!Cargo.Busy())Row298(Right,S(Bound,"name"),FString::Printf(TEXT("%d U"),I(Bound,"units")));')
    s=patch(s,'        PortStory(Right,S(OrderState,"order_key"));','')
    s=patch(s,'        if(C.FinalReturn())return C.TransferOutbound()?TEXT("已卸完，等空车归位。"):TEXT("装货完毕，等空车归位。");','')
    s=section(s,'        if(C.Busy()){\n        if(C.Waiting)return TEXT("搬运车受阻，','        return !G.Aboard()', '''        if(C.Busy())return TEXT("搬运车归位后可启航");
''')
    s=patch(s,'if(!Handling.Busy())return DockReady()?FString(TEXT("可以启航。")):DepartureCause();',
                '''if(!Handling.Busy())return DepartureCause();
                if(!Handling.Waiting&&Handling.FinalReturn()&&
                    (Refusal.IsEmpty()||FPlatformTime::Seconds()>=RefusalUntil))return FString();''')
    s=patch(s,'if(!C.Busy())return TEXT("已归位");','if(!C.Busy())return FString();')
    s=patch(s,'Right->AddSlot().AutoHeight().Padding(0,8)[StateLabel];','if(Cargo.Busy())Right->AddSlot().AutoHeight().Padding(0,8)[StateLabel];')
    s=patch(s,'Dock?WFEconomy::PortName(G.Flight.State.Dock):TEXT("作业")',
               'Dock?WFEconomy::PortName(G.Flight.State.Dock):G.Cargo.Busy()?(G.Cargo.TransferOutbound()?TEXT("卸货"):TEXT("装货")):TEXT("船务")')
    s=patch(s,'    Header->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(TEXT("下一趟"),30',
              '    Header->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(TEXT("本港报价"),30')
    s=patch(s,'Frame->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Bottom)\n                        .Padding(0,0,0,39)[NavEdge(Plate,',
               'Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top)\n                        .Padding(34,88,0,0)[NavEdge(Plate,')
    write(f,s)

    f='WayfarerHoldPlan298.h'
    s=read(f)
    s=section(s,'        if(Outbound||Received){','        if(Cargo.UsesCustomRig()&&Cargo.RoverVisible){','')
    s=patch(s,'        const int Received=Cargo.ReceivedThisBatch();','')
    s=patch(s,'                Text(L+10,T+15,Where,17,Dim);\n                Text(L+10,T+62,TEXT("未安装"),18,Dim);',
               '''                if((J==2||J==4)&&!Cargo.UsesCustomRig()&&Upgrade<1){
                    if(J==2)Text(L+10,T+27,TEXT("扩展位未安装"),17,Dim);
                }else{
                    Text(L+10,T+15,Where,17,Dim);
                    Text(L+10,T+62,TEXT("未安装"),18,Dim);
                }''')
    write(f,s)

    f='WayfarerClientHUD.cpp'
    s=patch(read(f),'        if(!DisplayToast.IsEmpty() && G.Cargo.Busy() && G.Panel.IsEmpty() && !G.Paused &&',
    '''        // Suppress only the exact routine acknowledgements on the
        // surface that already renders their result. Journal stays intact.
        if(!DisplayToast.IsEmpty()&&G.Panel.IsEmpty()&&!G.Paused&&BenchAvailable()&&!ExtraServices&&
            LastMessage==G.Message&&DisplayToast==WFUI226::ShortText(WFUI225::Toast(G))){
            if(Bench==EBench::Dock&&DockSection==TEXT("orders")&&
                ((LastMessage==TEXT("委托已接取，可一键装货。")&&G.Session.Allowed(TEXT("load")))||
                (LastMessage==TEXT("本站订单已刷新。")&&G.Session.Stage()==TEXT("available"))))return {};
            if(Bench==EBench::Work&&!RepairSection&&!G.Cargo.Busy()&&
                (LastMessage==TEXT("交付完成 · 搬运车已归位")||LastMessage==TEXT("货物已装载并固定。")))return {};
        }
        if(!DisplayToast.IsEmpty() && G.Cargo.Busy() && G.Panel.IsEmpty() && !G.Paused &&''')
    write(f,s)
