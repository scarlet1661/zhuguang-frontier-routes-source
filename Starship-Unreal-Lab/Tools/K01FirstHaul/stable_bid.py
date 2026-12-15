"""Preserve working quotes while the quay's service clock advances.

The campaign snapshot still owns quay_time. Only the comparison between
two commerce panels excludes this counter, never the save or commit.
"""

def apply(read,write,unit,patch,version):
    f='WayfarerSession.h'
    a='double BerthSeconds() const;'
    write(f,patch(read(f),a,a+'\n    FString QuoteContext() const;'))
    f='WayfarerSession.cpp'
    a='double FWayfarerSession::BerthSeconds() const {'
    write(f,patch(read(f),a,'''FString FWayfarerSession::QuoteContext() const {
    if(!State)return {};
    if(!Has(State,"quay_time"))return Json(State);
    // FJsonValue children are immutable for the duration of this read.
    // Build a separate top-level view. Do not edit the authoritative clock.
    const auto Snapshot=Make();
    Snapshot->Values=State->Values;
    Snapshot->RemoveField(TEXT("quay_time"));
    return Json(Snapshot);
}
'''+a))
    for panel,n in [('Trade',1),('Manufacturing',1),('Shipyard',2)]:
        f='Wayfarer'+panel+'Panel.cpp'
        s=read(f)
        k='Json(G.Session.Data())'
        assert s.count(k)==n and s.count('G.Flight.State.Dock+TEXT("|")')==n
        s=s.replace(k,'G.Session.QuoteContext()')
        if panel=='Trade':
            s=patch(s,'Any campaign or','Any business or')
        write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    # A rack transfer after settlement is an inventory event, not a new
    # accounting period. Never present an empty period as the last result.
    a='const bool JustPaid=Runtime->Game->Session.Stage()==TEXT("settled")&&B(Summary,"hasSettlement")&&I(Current,"begin")>I(Current,"end");'
    s=patch(s,a,'''const bool JustPaid=[&](){
            if(!B(Summary,"hasSettlement"))return false;
            const auto Rows=A(M(D,"economy"),"ledger");
            for(int J=I(Current,"begin");J<=I(Current,"end");++J){
                if(!Rows.IsValidIndex(J))return false;
                const auto Event=Rows[J]->AsObject();
                if(!Event||S(Event,"kind")!=TEXT("port_rack")||N(Event,"delta")!=0.)return false;
            }
            return true;
        }();''')
    s=patch(s,'Row298(Mid,TEXT("委托净收"),CR298(I(Window,"freightNet")),WFBenchColor::Good,true);',
        '''const bool PaidOnly=JustPaid&&I(Window,"begin")==I(Window,"end");
        const auto Last=M(Summary,"latest");
        if(JustPaid||I(Window,"freightNet"))
            Row298(Mid,JustPaid&&B(Last,"known")?S(Last,"name"):FString(TEXT("委托净收")),CR298(I(Window,"freightNet")),WFBenchColor::Good,true);
        if(I(Window,"trades")>0){''')
    s=patch(s,'Mid->AddSlot().AutoHeight()[ProfitRow];','''Mid->AddSlot().AutoHeight()[ProfitRow];
        }
        if(I(Window,"maintenance"))''')
    s=patch(s,'Row298(Mid,TEXT("已实现"),','if(!PaidOnly && I(Window,"realized")!=I(Window,"freightNet"))Row298(Mid,TEXT("已实现"),')
    s=patch(s,'Line(Right,TEXT("现金"),30);Row298(Right,TEXT("期间净变动"),','''Line(Right,TEXT("现金"),30);
        if(!PaidOnly&&I(Window,"cashDelta")!=I(Window,"realized"))Row298(Right,TEXT("期间净变动"),''')
    s=patch(s,'Row298(Right,TEXT("当前在船成本"),','if(I(Summary,"inventoryCost"))Row298(Right,TEXT("当前在船成本"),')
    s=patch(s,'if(DockSection==TEXT("orders"))BalanceStub(Left);',
            'if(DockSection==TEXT("orders")||DockSection==TEXT("ledger"))BalanceStub(Left);')
    # Avoid repeating the balance from the persistent dock margin.
    s=patch(s,'Row298(Right,TEXT("当前余额"),CR298(I(D,"credits")),WFBenchColor::Text,true);',
            '''if(!JustPaid&&I(Current,"begin")>I(Current,"end"))Line(Mid,TEXT("本期还没有收支"),18);''')
    s=patch(s,'Line(Right,TEXT("现金"),30);','Line(Right,TEXT("资金流水"),30);')
    # Use the same destination photograph footprint regardless of whether the
    # contract actually names its receiving team. Never make up a client.
    a='if(!Receiver.IsEmpty())ChartWindow(Detail,S(Q,"destination"),TEXT("收货方"),false,Receiver);'
    s=patch(s,a,'''ChartWindow(Detail,S(Q,"destination"),Receiver.IsEmpty()?FString():FString(TEXT("收货方")),false,Receiver);''')
    s=patch(s,'+SOverlay::Slot().Padding(Wide?33.f:23.f,0).VAlign(VAlign_Center).HAlign(HAlign_Left)[Title]',
              '''+SOverlay::Slot().Padding(Wide?33.f:23.f,0).VAlign(VAlign_Center).HAlign(HAlign_Left)
                    [SNew(SBox).Visibility(Caption.IsEmpty()?EVisibility::Collapsed:EVisibility::HitTestInvisible)[Title]]''')
    # Present two possible futures explicitly labelled, never stacked prose.
    s=patch(s,'Line(Details,Left>=0?FString::Printf(TEXT("再接「%s」后还剩 %d U。"),*S(Remembered,"name"),Left):\n                     FString::Printf(TEXT("再接「%s」会少 %d U 舱位。"),*S(Remembered,"name"),-Left),17);',
              '''Row298(Details,FString::Printf(TEXT("再接%s"),*S(Remembered,"name")),
                        Left>=0?FString::Printf(TEXT("余 %d U"),Left):FString::Printf(TEXT("缺 %d U"),-Left),
                        Left<0?WFBenchColor::Loss:WFBenchColor::Secondary);''')
    write(f,s)
