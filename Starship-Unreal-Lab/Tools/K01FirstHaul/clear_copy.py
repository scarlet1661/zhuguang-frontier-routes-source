"""One owner for each live quantity, destination, interlock and transaction."""
def apply(read,write,unit,patch,version):
    def cut(s,left,right,body):
        assert s.count(left)==1,left
        i=s.index(left)
        return s[:i]+body+s[s.index(right,i+len(left)):]
    f="WayfarerNavigation580.inl"
    s=read(f)
    s=patch(s,'NavigationDepart580();},B(D,"canDepart"),false,true,false,EBenchControl::Action,21,false)',
            'NavigationDepart580();},B(D,"canDepart"),false,!(HasPortBoard()&&UI.Units==0),false,EBenchControl::Action,21,false)')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    s=patch(s,'Title->AddSlot().AutoHeight().Padding(0,16,0,0).HAlign(HAlign_Left)\n        [GaugeRail(43.f,2.f,Place==TEXT("meadow")?WFBenchColor::Good:WFBenchColor::Amber)];','')
    # A row already carries its destination. Use the adjacent photo to say
    # WHO, not to repeat the port or its name. Keep cargo temperature once.
    s=patch(s,'B(Q,"active")?TEXT("预留后余舱"):TEXT("接单后余舱")','B(Q,"active")?TEXT("余舱"):TEXT("接单后余舱")')
    s=patch(s,'FString::Printf(TEXT("%d U"),Free),26','FString::Printf(TEXT("%d / %d U"),Free,Capacity),24')
    s=patch(s,'Paid?TEXT("交付港"):TEXT("收货港")','Paid?TEXT("交付港"):TEXT("送往")')
    s=patch(s,'void CargoSlip(TSharedRef<SVerticalBox> Body,const Map& Quote,const Map& Data){',
        'bool CargoSlip(TSharedRef<SVerticalBox> Body,const Map& Quote,const Map& Data,int Capacity){')
    s=patch(s,'if(!Batch||Batch->Id!=S(Quote,"id"))return;','if(!Batch||Batch->Id!=S(Quote,"id"))return false;')
    s=patch(s,'    Body->AddSlot().AutoHeight().Padding(0,9)[WatchLabel(TEXT("运单明细"),19,WFBenchColor::Secondary)];',
        '''    if(!Paid)ExpectedHold(Body,Quote,Capacity,false,true);
    Ruling(Body,4.f);''')
    s=patch(s,'[SNew(SScrollBox)+SScrollBox::Slot()[Items]];\n}\nvoid BalanceStub',
              '[SNew(SScrollBox)+SScrollBox::Slot()[Items]];\n    return true;\n}\nvoid BalanceStub')
    s=patch(s,'if(!Browsing)CargoSlip(Mid,Q,D);','const bool IssuedSlip=!Browsing&&CargoSlip(Mid,Q,D,WFEconomy::Capacity(E));')
    s=patch(s,'        ExpectedHold(Detail,Q,','        if(!IssuedSlip)ExpectedHold(Detail,Q,')
    s=patch(s,'else Line(Detail,Continuing?TEXT("中途停靠"):B(Q,"settled")?TEXT("结算"):TEXT("运费"),28);',
        '''else if(Continuing)Line(Detail,TEXT("中途停靠"),28);''')
    s=patch(s,'BenchAction(TEXT("order:work"),TEXT("看装货   F3")','BenchAction(TEXT("order:work"),TEXT("查看作业   F3")')
    s=patch(s,'            if(C.Busy())return FString::Printf(TEXT("舱容   %d U"),UI.Capacity);\n','')
    s=patch(s,'    ChartWindow(Right,Promised?S(Ticket,"destination"):G.Session.Dock(),Promised?TEXT("送往"):InPort?TEXT("交付港"):TEXT("停靠港"));','''    const FString TransferPort=Promised?S(Ticket,"destination"):G.Session.Dock();
    if(!TransferPort.IsEmpty()){
        const auto Name=WFEconomy::PortName(TransferPort);
        const auto Role=Promised?TEXT("送往"):InPort?TEXT("交付港"):TEXT("停靠港");
        Row298(Right,Role,Name,WFBenchColor::Text,true);
        Ruling(Right,12.f);
    }''')
    s=cut(s,'    if(Cargo.Busy()&&G.Seated){\n        Right->AddSlot()','for(FString Action:{TEXT("load")','    ')
    s=patch(s,'auto StateLabel=Dynamic([this](){return TruckStatus(Runtime->Game->Cargo);},23);',
        '''auto StateLabel=Dynamic([this](){
            const auto& LiveCart=Runtime->Game->Cargo;
            if(LiveCart.Waiting)return FString();
            if(LiveCart.FinalReturn()&&(LiveCart.UsesCustomRig()||LiveCart.Retract<=.01f))return FString();
            return TruckStatus(LiveCart);
        },23);''')
    s=cut(s,'                if(!Handling.Waiting&&Handling.FinalReturn()','            return DepartureCause();','')
    s=patch(s,'if(!Handling.Busy())return DepartureCause();\n            return DepartureCause();','return DepartureCause();')
    s=patch(s,'                const auto& Handling=Runtime->Game->Cargo;\n                return DepartureCause();','                return DepartureCause();')
    # Never collapse or move command targets as pallets change hands.
    # Left plan owns live ship volume, right column owns the cart and stores.
    s=patch(s,'void ParcelGauge(TSharedRef<SVerticalBox> Body){','void ParcelGauge(TSharedRef<SVerticalBox> Body,bool WithPlan=false){')
    s=patch(s,'    for(int j=0;j<3;++j){\n        auto Col=SNew(SVerticalBox);','''    const bool ShowRack=!WithPlan||Runtime->Game->Cargo.TransferOutbound();
    for(int j=0;j<(ShowRack?3:2);++j){
        auto Col=SNew(SVerticalBox);''')
    s=patch(s,'        Cells->AddSlot().FillWidth(1.f)[Col];\n        if(j!=2)Cells->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,17,0)\n            [GaugeRail(1.f,52.f,WFBenchColor::Rule)];','''        Cells->AddSlot().FillWidth(1.f)[SNew(SBox).Visibility_Lambda([this,j](){
            const auto& M=Runtime->Game->Cargo;
            const bool Visible=j==0?M.PendingUnits()>OnTruck(M):j==1?OnTruck(M)>0:true;
            return Visible?EVisibility::HitTestInvisible:EVisibility::Collapsed;
        })[Col]];''')
    s=patch(s,'if(Cargo.Busy())ParcelGauge(Right);','if(Cargo.Busy())ParcelGauge(Right,!(ReadingBerthBoard&&CanReadBerthBoard()&&SameBerthBill()));')
    s=patch(s,'    Ruling(Body,9.f);\n    Body->AddSlot().AutoHeight()[Cells];','''    Body->AddSlot().AutoHeight().Padding(0,8,0,11)[Cells];''')
    write(f,s)
    f="WayfarerClientHUD.cpp"
    s=read(f)
    s=patch(s,'TEXT("E 入座驾驶")','TEXT("E 入座")')
    s=patch(s,'Shore?TEXT("○  登船口"):TEXT("○  当前目标")','Shore?TEXT("○  红隼舷梯"):TEXT("○  当前目标")')
    s=patch(s,'SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Padding(FMargin(10,4))[\n                Legend',
        '''SNew(SBorder).Visibility_Lambda([this](){
                return SideFeed||PortLens?EVisibility::HitTestInvisible:EVisibility::Collapsed;
            }).BorderImage(Theme->Brush(TEXT("toast"))).Padding(FMargin(10,4))[
                Legend''')
    s=patch(s,'TEXT("收货港"),WFEconomy::PortName(S(Active,"destination"))','TEXT("送往"),WFEconomy::PortName(S(Active,"destination"))')
    write(f,s)
    f='WayfarerInterfaceCopy225.inl'
    s=read(f)
    s=patch(s,'TEXT("E 入座驾驶")','TEXT("E 入座")')
    write(f,s)
    f='WayfarerHoldPlan298.h'
    s=read(f)
    s=patch(s,'Text(2,2,TEXT("货位分布"),18,Guide);','')
    s=patch(s,'AtRest?TEXT("已归位"):TEXT("库内停车")','AtRest?TEXT("已归位"):TEXT("车位")')
    write(f,s)
