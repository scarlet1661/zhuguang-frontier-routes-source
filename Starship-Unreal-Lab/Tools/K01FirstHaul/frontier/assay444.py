"""T0049. Display the deliverable price, including remaining handling and refining time."""


def install(change, read, unit):
    change('Workbench298.inl',
        ('enum{Cart121=18};           // seconds for a cart to bring a lot of up to eight units aboard and return\n', ''),
        ('struct FDrillBid347 {', 'enum{Cart121=18}; // Up to eight units aboard and the cart back at rest.\nstruct FDrillBid347 {'),
        ('q.Sale=ZGAssay::net(sample,port,now);', 'q.Sale=ZGAssay::net(sample,port,sample.Clock+Cart121);'),
        ('0 when the ship is there, or when the way cannot be reckoned', '0 at this port, -1 for a route not found'),
        ('return Left(now)>Work;', 'return Trip>=0&&Left(now)>Work;'),
        ('''        if(!Near(now))return TEXT("已赶不上");
        return Trip?FString::Printf(TEXT("%d 秒内启航"),Left(now)):FString::Printf(TEXT("余 %d 秒"),Left(now));''',
         '''        if(Trip<0)return TEXT("航程未知");
        if(!Near(now))return TEXT("已赶不上");
        if(Work)return FString::Printf(TEXT("约 %d 秒内开工"),Left(now)-Work);
        return Trip?FString::Printf(TEXT("约 %d 秒内启航"),Left(now)):FString::Printf(TEXT("余 %d 秒"),Left(now));'''),
        ('int work=0,bool refined=false){', 'int work,int extra){'),
        ('b.Work=work+(b.Ask.Refined&&!refined?15:0);     // fifteen seconds for the mill',
         'b.Work=work;'),
        ('ZGChill355::Drive112=WFDrive112::Grade(E,FMath::Max(WFEconomy::Units(E),b.Ask.Units));',
         'TGuardValue<float> drive444(ZGChill355::Drive112,WFDrive112::Grade(E,WFEconomy::Units(E)+extra));'),
        ('if(way)b.Trip=way+10;', 'b.Trip=way>0?way+10:-1;'),
        ('return probe+FDrillBid347::Quote(core,ZGAssay::Share,rock,ZGAssay::Belt,at,0,0,false,false).Seconds+Cart121;',
         '''const auto quote=FDrillBid347::Quote(core,ZGAssay::Share,rock,ZGAssay::Belt,at,0,0,false,false);
    // Before taking a sample use only the visible thickness and the toll mill's posted duration.
    return probe+quote.Seconds+Cart121+(ZGAssay::want(rock,face).Refined?4+quote.Units:0);'''),
        ('c.Ready-at):b.Drill,at));','c.Ready-at):b.Drill,at),b.Units);'),
        ('        Notice121(Right,buyer,reach);', '        if(!c.waiting())Notice121(Right,buyer,reach);'),
        ('.Need(reach?buyer.Ask.Units:0).Choose(choose)];',
         '''.Need(reach?buyer.Ask.Units:0).Choose(choose)];
        if(reach)Right->AddSlot().AutoHeight().Padding(0,0,0,3)[WatchLabel(TEXT("短线表示够量，品位需取芯确认"),16,WFBenchColor::Secondary)];'''),
        ('TEXT("金属低 %.1f%%")','TEXT("品位差 %.1f 个百分点")'),
        ('TEXT("%d U 起，金属 %d%% 以上")', 'TEXT("%d U 起，品位 %d%% 以上")'),
        ('static int Filled121(const ZGAssay::Lot& lot,const FBuyer121& b,int at){',
         '''static int Filled121(const ZGAssay::Lot& lot,const FBuyer121& b,int at,int cash,int* delay=nullptr,bool* outsourced=nullptr){'''),
        ('    at=FMath::Max(at,lot.Clock);',
         '''    if(b.Trip<0||cash<0)return 0;
    at=FMath::Max(at,lot.Clock);'''),
        ('ZGAssay::net(lot,w.Port,at)-lot.Cost', 'ZGAssay::net(lot,w.Port,at+b.Trip)-lot.Cost'),
        ('if(q.Wait&&ZGAssay::meets(q.Packed,w,w.Port,at+q.Wait+b.Trip))best=FMath::Max(best,q.Profit(at));',
         '''if(!q.Wait||q.Fee>cash||!ZGAssay::meets(q.Packed,w,w.Port,at+q.Wait+b.Trip))continue;
        const int value=q.Profit(at+b.Trip);
        if(value>best){
            best=value;
            if(delay)*delay=q.Wait;
            if(outsourced)*outsourced=toll;
        }'''),
        ('const auto buyer=Buyer121(l.Rock,l.Lease,split.Seconds+Cart121);',
         '''auto buyer=Buyer121(l.Rock,l.Lease,split.Seconds+Cart121,split.Units);
        const int arrival444=at+buyer.Work;
        // Track the first price change among the three funding options, then rebuild
        // with the best options still affordable before the deadline.
        int next444=0;
        auto value444=[&](const FDrillBid347& bid){
            int delay444=0;
            const int value=Filled121(bid.Aboard,buyer,arrival444,cash-bid.Advance,&delay444);
            if(value>0)next444=FMath::Max(next444,delay444);
            return value;
        };
        const int split444=value444(split),hire444=value444(hire),ship444=value444(ship);
        buyer.Work+=next444;
        if(buyer.Near(at))Late121=buyer.Ask.Until-buyer.Trip-buyer.Work;'''),
        ('const bool sold=reach&&gap.IsEmpty()&&(buyer.Port!=port||buyer.Ask.Refined);',
         '''const bool possible444=aboard?ship444>0:split444>0||hire444>0;
        const bool sold=reach&&possible444&&gap.IsEmpty()&&(buyer.Port!=port||buyer.Ask.Refined);'''),
        ('if(reach)Taken121(Right,buyer,gap);',
         '''if(reach)Taken121(Right,buyer,possible444||!gap.IsEmpty()?gap:FString(TEXT("精炼后赶不上")));'''),
        ('if(sold)last(figures,SNew(STextBlock).Text(T(CR298(Filled121(bid.Aboard,buyer,at)))).Font(FigureFace(26,24)).ColorAndOpacity(ink));',
         '''if(sold){
                const int paid444=bid.Action==hire.Action?hire444:bid.Action==ship.Action?ship444:split444;
                last(figures,SNew(STextBlock).Text(T(paid444>0?CR298(paid444):FString(TEXT("—")))).Font(FigureFace(26,24)).ColorAndOpacity(ink));
            }'''),
        ('''    const auto b=Buyer121(l.Rock,l.Lease,0,!first);
    const int money=Filled121(l,b,at);''',
         '''    auto b=Buyer121(l.Rock,l.Lease,0,0);
    bool toll444=false;
    const int money=Filled121(l,b,at,I(Runtime->Game->Session.Data(),"credits"),&b.Work,&toll444);
    if(b.Near(at))Late121=b.Ask.Until-b.Trip-b.Work;'''),
        ('(mill?TEXT("精炼后送"):TEXT("送"))', '(mill?(toll444?TEXT("委托后送"):TEXT("自洗后送")):TEXT("送"))'),
        ('return !here?b.Clock(now):mill?FString::Printf(TEXT("精矿加价还有 %d 秒"),left):FString::Printf(TEXT("此价还有 %d 秒"),left);',
         'return !here||mill?b.Clock(now):FString::Printf(TEXT("此价还有 %d 秒"),left);'))
