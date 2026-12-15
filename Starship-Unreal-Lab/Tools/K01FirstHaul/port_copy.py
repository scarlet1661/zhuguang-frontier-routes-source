"""Keep transient directions, the receipt and the skipper's history separate."""
def apply(read,write,unit,patch,version):
    f='WayfarerClientHUD.cpp'
    s=read(f)
    # Retain the original durable records, and fold the actual selection/
    # acceptance pair only when consecutive. A booking can fail on save.
    s=patch(s,'        PortLog.Add(FPortLogRow{Timed?', '''        if(Note==TEXT("更新本港委托")||Note.StartsWith(TEXT("已载入存档：")))return;
        if(Note==TEXT("接取委托")&&!PortLog.IsEmpty()){
            auto& Choice=PortLog.Last();
            FString Job=Choice.Note;
            if(Job.RemoveFromStart(TEXT("已选择「"))&&Job.RemoveFromEnd(TEXT("」。"))&&!Job.IsEmpty()){
                Choice.Note=TEXT("接取「")+Job+TEXT("」");
                if(Timed)Choice.Time=FDateTime::Now().ToString(TEXT("%H:%M"));
                return;
            }
        }
        PortLog.Add(FPortLogRow{Timed?''')
    old='''            for(int j=PortLog.Num()-1;j>=0;--j){
                const auto& Note=PortLog[j];
                Entry(Note.Time,Note.Note,j==PortLog.Num()-1);'''
    block='''            auto Receipts=SNew(SVerticalBox);
            const auto Summary=WFBusiness::Summary(D);
            const auto Bill=M(D,"receipt"),Last=M(Summary,"latest");
            Row298(Receipts,TEXT("余额"),CR298(I(D,"credits")),WFBenchColor::Text,true);
            if(B(Summary,"hasSettlement")){
                Ruling(Receipts);'''
    s=patch(s,block,'''            if(HasSlip){''')
    s=patch(s,old,'''            auto Receipts=SNew(SVerticalBox);
            const auto Summary=WFBusiness::Summary(D);
            const auto Bill=M(D,"receipt"),Last=M(Summary,"latest");
            const bool HasSlip=B(Summary,"hasSettlement");
            bool Link=HasSlip&&Has(Bill,"net")&&S(Bill,"id")==S(Last,"id");
            for(int j=PortLog.Num()-1;j>=0;--j){
                const auto& Note=PortLog[j];
                FString LineCopy=Note.Note;
                if(Link&&LineCopy.StartsWith(TEXT("运费入账  "))){
                    Link=false;
                    if(LineCopy==FString::Printf(TEXT("运费入账  %+d CR"),I(Bill,"net")))LineCopy=TEXT("运费已入账");
                }
                Entry(Note.Time,LineCopy,j==PortLog.Num()-1);''')
    s=patch(s,'            Columns->AddSlot().FillWidth(1.f)[WorkbenchColumn(SNew(SScrollBox)+SScrollBox::Slot()[Receipts])];',
        '''            if(!HasSlip&&G.Session.Stage()!=TEXT("available")){
                const auto Active=G.Session.OrderOffer(S(D,"order_key"));
                if(B(Active,"active")){
                    Row298(Receipts,TEXT("收货港"),WFEconomy::PortName(S(Active,"destination")));
                    Row298(Receipts,TEXT("委托量"),FString::Printf(TEXT("%d U"),I(Active,"units")));
                }
            }
            if(Receipts->GetChildren()->Num()>0)
                Columns->AddSlot().FillWidth(1.f)[WorkbenchColumn(SNew(SScrollBox)+SScrollBox::Slot()[Receipts])];''')
    write(f,s)

    f='WayfarerNavigation580.inl'
    s=read(f)
    s=patch(s,'        const bool Both=Direct.Num()&&Elsewhere.Num();',
       '''        const int32 Chosen=Elsewhere.IndexOfByPredicate([&](const Map& Q){return S(Q,"id")==NavigationTask580;});
        if(Chosen>0){const auto Selected=Elsewhere[Chosen];Elsewhere.RemoveAt(Chosen);Elsewhere.Insert(Selected,0);}
        const bool Both=Direct.Num()&&Elsewhere.Num();''')
    s=patch(s,'            if(Remote){\n                Place=S(Task,"targetId").IsEmpty()?TEXT("异地"):Port;',
       '''            if(Remote){
                if(Id!=NavigationTask580||S(Task,"targetId")!=Target)Place=S(Task,"targetId").IsEmpty()?TEXT("异地"):Port;''')
    write(f,s)

    f='WayfarerWorkbench298.inl'
    s=read(f)
    # Market freight is not the player's profit until its actual payment.
    s=patch(s,'        Row298(Right,TEXT("余额"),CR298(I(OrderState,"credits")));',
       '''        if(SplitBill||I(OrderState,"credits")!=I(LastReceipt,"net"))
            Row298(Right,TEXT("余额"),CR298(I(OrderState,"credits")));''')
    s=patch(s,'''        if(Phase==TEXT("shortage")&&I(Site,"remaining")>0){
            if(!B(Site,"bookedSupply")||(Pump&&S(D,"order_key")==Selected))
                Caption=FString::Printf(TEXT("麦穗农业合作社的三号温室还缺 %d U 泵件。"),I(Site,"remaining"));
            else Caption=TEXT("泵件已有人承运，合作社还在等货。");''',
       '''        if(Phase==TEXT("shortage")&&I(Site,"remaining")>0){
            if(Pump&&B(Site,"bookedSupply")&&S(D,"order_key")==Selected)
                Caption=TEXT("三号温室停机待修");
            else if(B(Site,"bookedSupply"))Caption=TEXT("泵件在途");
            else if(Harvest)Caption=TEXT("三号温室复产后才有收成可运。");
            else Caption=FString::Printf(TEXT("三号温室还缺 %d U 泵件。"),I(Site,"remaining"));''')
    s=patch(s,'        if(AwayOrders&&Preview==TEXT("greenhouse"))return;',
       '''        if(AwayOrders&&Preview==TEXT("greenhouse"))return;
        if(AwayOrders&&Preview==TEXT("meadow_return")){
            const auto State=WFRegion::Customer(E);
            if(S(State,"chain")!=TEXT("return_available")||I(State,"foodStock")<I(Q,"units")){
                if(G.Seated&&G.Session.FreeFlight())BenchAction(TEXT("order:route"),TEXT("查看航线"),[this](){
                    if(!Runtime->Game->Seated||!Runtime->Game->Session.FreeFlight())return;
                    OpenNavigation580();
                    NavigationTaskClick580(TEXT("meadow_return"));
                },!G.Cargo.Busy()&&!G.Session.ReadOnly,true);
                return;
            }
        }''')
    s=patch(s,'            const FString LabelHere=TEXT("查看航线 · ")+WFEconomy::PortName(Pickup->FixedOrigin);',
       '            const FString LabelHere=TEXT("查看航线");')
    s=patch(s,'''            Detail->AddSlot().AutoHeight().Padding(0,10,0,0)[WatchLabel(
        G.Session.Allowed(TEXT("load"))?TEXT("待装货"):TEXT("已接单"),21,WFBenchColor::Good)];''',
       '''            if(!G.Session.Allowed(TEXT("load"))&&!G.Cargo.Busy())
                Detail->AddSlot().AutoHeight().Padding(0,10,0,0)[WatchLabel(
                    I(D,"loaded")>0?TEXT("已装船"):TEXT("已接单"),21,WFBenchColor::Good)];''')
    write(f,s)
