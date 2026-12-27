"""Show how much of this bill is physically signed before giving up a slot."""
def install(change, read, unit):
    src=read('WayfarerWorkbench298.inl')
    start=src.index('    FString WatchReturn;')
    end=src.index('// Shared cargo:',start)
    before='''const bool closing=both&&WatchReturn==ReturnStamp298(Board,seat,TEXT("watch:end"));'''
    after='''const FString Exit343=phase==TEXT("open")?TEXT("watch:cancel"):phase==TEXT("called")?TEXT("watch:leave"):TEXT("watch:end");
        if(!WatchReturn.IsEmpty()&&WatchReturn!=ReturnStamp298(Board,seat,Exit343))WatchReturn.Reset();
        const bool closing=!WatchReturn.IsEmpty();'''
    booking='''BenchAction(TEXT("watch:cancel"),TEXT("撤回退款"),order(seat,TEXT("cancel")),edit);'''
    called='''if(captain||!linked||B(seat,"mayWithdraw"))BenchAction(TEXT("watch:leave"),captain?TEXT("撤回并退款"):TEXT("退出岗位"),order(seat,TEXT("release")),edit);'''
    release='''const auto Issue343=M(relief,"handover");
    if(I(Issue343,"batch")==I(call,"number")&&S(Issue343,"port")==site&&
       (ownDue>0||phase==TEXT("released")||I(Issue343,"settled")>0)){
        Manifest343(panel,Issue343);
        if(ownDue>0&&!Has(relief,"release")){
            Row298(side,TEXT("可让出"),TEXT("0 U"),dim);
            if(Has(M(M(board,"crew"),"active"),"number"))Kicker(side,TEXT("货管席仍在用"),amber);
            else if(S(mine,"dispatch")!=TEXT("booked"))Kicker(side,TEXT("货已交运，补班锁定"),dim);
        }
    }
    // The release applies to one shift allocation, not necessarily the entire bill.'''
    change('Workbench298.inl',
        (src[start:end],unit('handover343.inl')),
        (before,after),
        (booking,'''Manifest343(sheet,M(seat,"handover"));
            if(closing)Cost343(side,seat);
            BenchActions->AddSlot().AutoHeight().Padding(0,4)[WatchReturn298(Board,seat,Exit343,TEXT("撤回退款"),edit)];'''),
        (called,'''Manifest343(sheet,M(seat,"handover"));
            if(closing||!captain)Cost343(side,seat);
            if(captain)BenchActions->AddSlot().AutoHeight().Padding(0,4)[WatchReturn298(Board,seat,Exit343,TEXT("撤回并退款"),edit)];
            else if(!linked||B(seat,"mayWithdraw"))BenchAction(TEXT("watch:leave"),TEXT("退出岗位"),order(seat,TEXT("release")),edit);'''),
        ('        if(!ready){','''        if(closing){
            Manifest343(sheet,M(seat,"handover"));
            Cost343(side,seat);
            if(I(seat,"carrying")>0)Row298(sheet,TEXT("车上锁定"),units(I(seat,"carrying")),WFBenchColor::Amber);
        }else if(!ready){'''),
        ('    // Nothing to give yet. Name the nearest real source and open the desk that already handles it.', '    '+release),
        ('Row298(side,TEXT("运单与运费"),TEXT("不变"));',
         '''Row298(side,TEXT("本次让出"),Units60(ownDue),amber);
            Row298(side,TEXT("运单与运费"),TEXT("不变"));'''),
        ('if(Give284!=lot||G.Session.ReadOnly||G.Cargo.Busy()||Has(G.Session.Data(),"lane_pending")||',
         '''const auto Live343=WFLane::QuayBoard();
                const auto Now343=M(M(Live343,"relief"),"release");
                if(!Live343||WFLane::QuayBusy()||I(Now343,"lot")!=lot||S(Now343,"job")!=S(req,"job")||
                   I(Now343,"batch")!=I(req,"batch")||I(Now343,"units")!=I(req,"units")||
                   S(Live343,"port")!=S(req,"port")){Give284=0;Rebuild();return;}
                if(Give284!=lot||G.Session.ReadOnly||G.Cargo.Busy()||Has(G.Session.Data(),"lane_pending")||'''),
        ('if(!Board){\n        WatchReturn.Reset();','if(!Board){\n        Give284=0;WatchReturn.Reset();'),
        ('if(QuaySheet==5){\n','if(QuaySheet!=5||!Has(M(Board,"relief"),"release"))Give284=0;\n    if(QuaySheet==5){\n'))
