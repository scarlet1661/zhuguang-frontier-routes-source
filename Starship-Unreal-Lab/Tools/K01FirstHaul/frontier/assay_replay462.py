"""Keep live ledger writes copy-on-write. Recompute every assay row in replay-owned storage."""


def install(change):
    survey = 'static bool survey(const Map& E,int op,int rock,int at,Map& receipt){'
    action = 'static bool action(const Map& E,int op,int site,int when,int cash,Map& receipt,bool transfer=false,int rules=2){'
    receive = 'static bool receive(const Map& E,int upto,int at){'
    intake = '    if(S(event,"kind")==TEXT("assay_intake")){'
    resume = '    // The memo may resume half way through this employment. Only count its verified prefix.'
    assay = 'Kind==TEXT("assay_work")||Kind==TEXT("assay_intake")||Kind==TEXT("assay_ping")'
    loop = '    for(int row=First;row<Rows.Num();++row)'
    change('Economy.cpp',
           (loop, '''    // Capacity reads the active ship's entire equipment history. Only
    // prospecting and clock ticks are known not to change the fit. Never
    // carry a limit across a different event, save or verified prefix.
    int32 assayLimit=-1;
''' + loop),
           ('        if(Kind==TEXT("market_open")){if(Has(Replay,',
            '        const bool assayRow=' + assay + ';\n'
            '        if(!assayRow&&Kind!=TEXT("district_shift"))assayLimit=-1;\n'
            '        if(Kind==TEXT("market_open")){if(Has(Replay,'),
           ('        else if(' + assay + '){', '''        else if(assayRow){
            if(assayLimit<0)assayLimit=Capacity(Replay);'''),
           ('!Bore::replay(Replay,Entry,int(Balance))', '!Bore::replay(Replay,Entry,int(Balance),assayLimit)'),
           ('static bool replay(const Map& E,const Map& event,int balance){\n    if(!Integer(Get(event,"at"))',
            'static bool replay(const Map& E,const Map& event,int balance,int32 limit){\n    if(!Integer(Get(event,"at"))'),
           ('when,Capacity(E)-Units(E),cash,rules)', 'when,(limit>=0?limit:Capacity(E))-Units(E),cash,rules)'),
           (survey, '''// Only replay() owns a mutable book. Live orders may share ledger
// snapshots with a quote, undo state or save; keep WFData::Add there.
static void postAssay(const Map& E,const Map& entry,List* scratch){
    if(scratch)scratch->Add(V(entry).Data);
    else Add(E,"ledger",entry);
}
''' + survey.replace('receipt){', 'receipt,List* scratch){')),
           ('    Add(E,"ledger",receipt);', '    postAssay(E,receipt,scratch);'),
           (action, action.replace('rules=2){', 'rules=2,List* scratch=nullptr,int32 limit=-1){')),
           ('return survey(E,op,site,when,receipt);', 'return survey(E,op,site,when,receipt,scratch);'),
           ('if(!transfer)Add(E,"ledger",log);', 'if(!transfer)postAssay(E,log,scratch);'),
           (receive, receive.replace('at){', 'at,List* scratch=nullptr){')),
           ('    Add(E,"ledger",event);\n    return intact(E);', '    postAssay(E,event,scratch);\n    return intact(E);'),
           (intake, '''    const auto book=Get(E,"ledger");
    List* rows=nullptr;
    if(!book||!book->TryGetArray(rows)||!rows)return false;
    const int32 before=rows->Num();
''' + intake),
           ('!receive(E,I(event,"to"),I(event,"at"))', '!receive(E,I(event,"to"),I(event,"at"),rows)'),
           ('balance,generated,false,rules))', 'balance,generated,false,rules,rows,limit))'),
           ('    return Equal(V(event).Data,A(E,"ledger").Last());\n}\n}\n',
            '''    return rows->Num()==before+1&&Get(E,"ledger")==book&&Equal(V(event).Data,rows->Last());
}
}
'''),
           (resume, '''    // A restored prefix can share its ledger array with the verified snapshot.
    // Detach the array once before appending. Existing entries stay immutable.
    if((First>0||Carried>0)&&First<Rows.Num())Set(Replay,"ledger",A(Replay,"ledger"));
''' + resume))
