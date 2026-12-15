"""Player, roster and crew economy. Current orders open a replay boundary
in the transaction ledger. Old saves never have their past prices rewritten.
"""
def apply(read,write,unit,patch,version):
    def file(key):return 'Wayfarer'+key+('' if '.' in key else '.cpp')
    def emit(k,text):write(file(k),text)
    def get(k):return read(file(k))
    def cut(s,a,b,value):
        i=s.index(a)
        return s[:i]+value+s[s.index(b,i):]
    s=get('Economy.h')
    hook='WAYFARERRUNTIME_API bool Settle(const Map& D,const FString& Id);'
    s=patch(s,hook,hook+'''
WAYFARERRUNTIME_API bool ReserveFreight(const Map& E,const Map& terms);
WAYFARERRUNTIME_API int DueFreight(const Map& D);
WAYFARERRUNTIME_API bool PostFreight(const Map& D,int count);
WAYFARERRUNTIME_API FString IntakeReason(const Map& E,const FString& order,const FString& port,int units);
WAYFARERRUNTIME_API FString PortWatch(const Map& D,const FString& order,const FString& dest,bool settled);''')
    emit('Economy.h',s)
    s=get('Economy')
    s=patch(s,'Map Orders()\n{',unit('dispatch.inl')+'\nMap Orders()\n{')
    s=patch(s,'        int32 Normal=Base(Port,Good,2);','''        if(Has(E,"dispatch")&&Port==TEXT("meadow")&&In(Good,{"parts","food"}))continue;
        int32 Normal=Base(Port,Good,2);''')
    s=patch(s,'double Demand=Focus(E,Port)==Good?.35:0;', '''double Demand=Focus(E,Port)==Good?.35:0;
    if(Has(E,"dispatch")&&Port==TEXT("meadow")&&Good==TEXT("food"))Normal=18;''')
    s=patch(s,'    double Factor=FMath::Clamp(1+.45','''    if(Has(E,"dispatch")&&Port==TEXT("meadow")&&Good==TEXT("parts")&&
       S(M(E,"frontier"),"phase")==TEXT("recovered"))Demand=Stock<2?.32:0;
    double Factor=FMath::Clamp(1+.45''')
    s=patch(s,'if(!Has(E,"market")||S(M(E,"market"),"last_port")==Port)return false;', '''if(!Has(E,"market")||S(M(E,"market"),"last_port")==Port)return false;
    if(B(Dispatch::ticket(E),"signed"))return false;
    const int AidBefore=Remaining(E),LastTurn=Dispatch::cycle(E);
    const bool PreviouslyOpen=S(M(E,"frontier"),"phase")==TEXT("recovered");
    ''')
    s=patch(s,'WFRelayProject::Advance(E);','''if(Has(E,"dispatch"))Dispatch::turn(E,LastTurn,PreviouslyOpen,AidBefore-Remaining(E));
    WFRelayProject::Advance(E);''')
    s=patch(s,'auto Good=Focus(E,Station);','''auto Good=Focus(E,Station);
        if(Has(E,"dispatch")&&Station==TEXT("meadow")&&In(Good,{"food","parts"}))continue;
        ''')
    s=patch(s,'    else if(Qty>I(Held,"units"))return Reject(','''    else if(IntakeFull(E,Port,Good,Qty))return Reject("麦穗仓库放不下这批货，减量或先运出一批。");
    else if(Qty>I(Held,"units"))return Reject(''')
    s=patch(s,'    if(!Buying&&Port==TEXT("meadow")&&Good==TEXT("parts")){int32 Used=FMath::Min(Qty,Unreserved(E));Stock->SetNumberField(Good,Count(Stock,Good)-Used);Supply(E,Used);}', '    NurseryTrade(E,Stock,Port,Good,Qty,Buying);')
    s=patch(s,'            if(!Buying&&Port==TEXT("meadow")&&Good==TEXT("parts")){int32 Used=FMath::Min(Qty,Unreserved(Replay));Stock->SetNumberField(Good,Count(Stock,Good)-Used);Supply(Replay,Used);}', '            NurseryTrade(Replay,Stock,Port,Good,Qty,Buying);')
    s=patch(s,'            int32 Total=TradeTotal(Replay,Port,Good,Qty,Buying,Quality);','''            if(!Buying&&IntakeFull(Replay,Port,Good,Qty))return false;
            int32 Total=TradeTotal(Replay,Port,Good,Qty,Buying,Quality);''')
    s=patch(s,'if(S(D,"order_key")==TEXT("greenhouse"))Supply(M(D,"economy"),8);','''if(!Dispatch::sign(M(D,"economy"),Entry))return false;
    if(S(D,"order_key")==TEXT("greenhouse")&&!Dispatch::ticket(M(D,"economy"))->Values.Num())Supply(M(D,"economy"),8);''')
    s=patch(s,'        else if(Kind==TEXT("frontier_open"))', '''        else if(Kind==TEXT("port_watch")){
            if(!Dispatch::start(Replay)||!Equal(Item,A(Replay,"ledger").Last()))return false;
        }
        else if(Kind==TEXT("port_book")){
            if(Contains(Paid,S(Entry,"id"))||!Dispatch::reserve(Replay,M(Entry,"terms"))||
               !Equal(Item,A(Replay,"ledger").Last()))return false;
        }
        else if(Kind==TEXT("port_rack")){
            if(!Contains(Paid,S(Entry,"id"))||!Dispatch::receive(Replay,S(Entry,"id"),I(Entry,"to"))||
               !Equal(Item,A(Replay,"ledger").Last()))return false;
        }
        else if(Kind==TEXT("frontier_open"))''')
    s=patch(s,'            if(Order==TEXT("relay_recovery"))RelayRecovered=true;', '''            if(!Dispatch::sign(Replay,Entry))return false;
            if(Order==TEXT("relay_recovery"))RelayRecovered=true;''')
    s=patch(s,'return false;Supply(Replay,8);}', 'return false;if(!Dispatch::ticket(Replay)->Values.Num())Supply(Replay,8);}')
    s=patch(s,'    auto Booking=WFRegion::Reservation(E);','''    if(!ManifestIntact(D,E,Replay))return false;
    auto Booking=WFRegion::Reservation(E);''')
    emit('Economy',s)

    s=get('Session')
    s=patch(s,'    const FString Origin=C->FixedOrigin.IsEmpty()?Dock():C->FixedOrigin;','''    if(!Locked&&Reason.IsEmpty()){
        Reason=WFEconomy::IntakeReason(E,Id,Destination,C->Units());
        if(!Reason.IsEmpty())AcceptReason=Reason;
    }
    const FString Origin=C->FixedOrigin.IsEmpty()?Dock():C->FixedOrigin;''')
    s=patch(s,'Message=TEXT("委托已接取，可一键装货。");','''if(!B(M(D,"voyage"),"legacy")&&!WFEconomy::ReserveFreight(M(D,"economy"),M(D,"contract_terms")))
            return Failure(TEXT("目的地仓位不足，请查看其他委托。"));
        Message=TEXT("委托已接取，可一键装货。");''')
    s=patch(s,'bool FWayfarerSession::Flush()', '''bool FWayfarerSession::PostFreight(int units){
    if(ReadOnly||!Persist)return false;
    auto Next=Clone(State);
    if(!WFEconomy::PostFreight(Next,units)||!Valid(Next)||!Persist(Next))return false;
    State=Next;
    NotifyChanged();
    return true;
}
bool FWayfarerSession::Flush()''')
    # The original two-step counter can sign only after the separate
    # handover has already parked. Do not start a second truck for that path.
    s=patch(s,'Set(D,"receipt",WFEconomy::Invoice(D));Set(M(D,"receipt"),"id",ContractId());Message=', '''Set(D,"receipt",WFEconomy::Invoice(D));Set(M(D,"receipt"),"id",ContractId());
        if(Stage()==TEXT("delivered")){
            const int total=4*I(D,"loaded");
            for(int j=0;j<5 && WFEconomy::DueFreight(D)>0;j++){
                if(!WFEconomy::PostFreight(D,FMath::Min(total,total-WFEconomy::DueFreight(D)+8)))return Failure(TEXT("接货数量不符。"));
            }
        }
        Message=''')
    emit('Session',s)
    emit('Session.h',patch(get('Session.h'),'    bool Flush();','    bool Flush();\n    bool PostFreight(int units);'))
    # A straight manifest may have been paid immediately before a crash.
    # Mark it at the initial mechanical pose in the very same atomic write.
    s=get('Cargo')
    hook='In(S(D,"order_key"),{"relief","greenhouse","meadow_return"})'
    assert s.count(hook)==2
    s=s.replace(hook,'In(S(D,"order_key"),{"relief","greenhouse","meadow_return","bulk","medical","precision","cold_bulk","industrial_bulk"})')
    s=patch(s,'(S(Before,"stage")==TEXT("rendezvous")&&S(After,"stage")==TEXT("settled"))','(In(S(Before,"stage"),{"rendezvous","handover"})&&S(After,"stage")==TEXT("settled"))')
    emit('Cargo',s)
    s=get('GameRuntime')
    s=patch(s,'        Save->DockMotion=Game?Game->Cargo.Handling(Payload):WFData::Map();','''        Save->DockMotion=Game?Game->Cargo.Handling(Payload):WFData::Map();
        if(Game&&!Save->DockMotion && S(Payload,"stage")==TEXT("settled") &&
            In(S(Game->Session.Data(),"stage"),{"rendezvous","handover"}) && WFEconomy::DueFreight(Payload)>0){
            auto Intake=Game->Cargo;
            if(!Intake.Enqueue(Game->Session.Data(),Payload))return false;
            Save->DockMotion=Intake.Handling(Payload);
            if(!Save->DockMotion)return false;
        }''')
    emit('GameRuntime','#include "WayfarerEconomy.h"\n'+s)
    s=get('Gameplay')
    s=patch(s,'const bool WasBusy=Cargo.Busy();Cargo.Tick(FMath::Min(Delta,.1f),BoardingReady,&Feet);','''const bool WasBusy=Cargo.Busy();
    const int due=WFEconomy::DueFreight(Session.Data());
    auto writeRack=[&](){
        if(!due||!Cargo.TransferOutbound()||!Cargo.ReceivedThisBatch()||
           Cargo.ReceivedThisBatch()+due<=4*I(Session.Data(),"loaded"))return true;
        if(Session.PostFreight(Cargo.ReceivedThisBatch())){
            if(IntakeRetry>0.)Message=CargoProgressMessage;
            IntakeRetry=0.;return true;
        }
        IntakeRetry=.96f;
        Message=TEXT("仓库回执未保存，搬运车等待重试。运费已入账。");
        return false;
    };
    if(IntakeRetry>0.){
        IntakeRetry=FMath::Max(.001f,IntakeRetry-FMath::Max(Delta,0.f));
        if(IntakeRetry>.001f||!writeRack())return;
    }
    const int before=Cargo.ReceivedThisBatch();
    Cargo.Tick(FMath::Min(Delta,.1f),BoardingReady,&Feet);
    if(due&&Cargo.ReceivedThisBatch()>before&&!writeRack())return;''')
    emit('Gameplay',s)
    s=get('Gameplay.h')
    s=patch(s,'    void TickCargo(', '    float IntakeRetry=0.f;\n    void TickCargo(')
    emit('Gameplay.h',s)

    s=get('Workbench298.inl')
    s=patch(s,'    if(Selected==TEXT("relief")&&AtLift&&G.Session.Dock()==TEXT("relay"))','''    const auto Here=G.Session.Dock();
    const auto Current=S(D,"stage");
    if(AtLift && Current==TEXT("settled") && (Selected==TEXT("relief")&&Here==TEXT("relay")||Pump||Harvest)){
        const auto Copy=Dynamic([this,Selected](){
            const auto Live=Runtime->Game->Session.Data();
            if(Selected==TEXT("meadow_return")&&!WFEconomy::DueFreight(Live))
                return FString(TEXT("启明港已收下合作社的第一批收成。"));
            return WFEconomy::PortWatch(Live,Selected,S(M(Live,"flight"),"dock"),true);
        },19);
        Copy->SetAutoWrapText(true);Box->AddSlot().AutoHeight().Padding(0,11,0,8)[Copy];
        return true;
    }
    if(AtBoard && Here==TEXT("relay") && Has(E,"dispatch")){
        auto r=M(M(E,"dispatch"),"observe");
        const int n=FMath::Min(I(r,"food"),FMath::Min(I(r,"medicine"),I(r,"water")));
        Caption=FString::Printf(TEXT("观测组余粮够 %d 班。本船累计送达 %d U，支线船送达 %d U。"),n,I(r,"own"),I(r,"feeder"));
    }
    if(Selected==TEXT("relief")&&AtLift&&G.Session.Dock()==TEXT("relay"))''')
    s=patch(s,'Caption=TEXT("给远望站中继阵列的值班人员送净水、营养食品和常温医疗包。");','Caption=WFEconomy::PortWatch(D,Selected,TEXT("relay"),false);')
    s=patch(s,'    if((Pump||Harvest||AtBoard)&&Has(E,"frontier")){','''    if(AtBoard&&Here==TEXT("meadow")&&Has(E,"dispatch")&&S(M(E,"frontier"),"phase")==TEXT("recovered"))
        Caption=WFEconomy::PortWatch(D,TEXT("greenhouse"),Here,false);
    if(Caption.IsEmpty()&&(Pump||Harvest||AtBoard)&&Has(E,"frontier")){''')
    s=patch(s,'    const auto Here=G.Session.Dock();','    const auto HomeDesk=G.Session.Dock();')
    a=s.index('    const auto HomeDesk=G.Session.Dock();')
    s=s[:a]+s[a:s.index('    if(Caption.IsEmpty()&&(Pump',a)].replace('Here','HomeDesk')+s[s.index('    if(Caption.IsEmpty()&&(Pump',a):]
    s=patch(s,'FString(TEXT("中继阵列的值班人员等着这批补给。"));','WFEconomy::PortWatch(GameNow.Session.Data(),TEXT("relief"),TEXT("relay"),false);')
    s=patch(s,'TEXT("三号温室正在装泵。到了下一座港口，就能查到首批收成的消息。")','TEXT("工人正在接管路，下个港口能查到进展。")')
    emit('Workbench298.inl',s)
