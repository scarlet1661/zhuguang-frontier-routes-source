"""T0037. Record external aid in the shift that actually paid it. Old saves don't accrue back pay."""
def install(change,read,unit):
    # v1 histories have no rescue service. Continue to replay all of those shifts as written.
    # Once a lot has landed, don't accept its omission inside a compressed run of shifts.
    change('Catalog.cpp', ('N(M(M(D,"economy"),"district"),"rules")>1',
                           'N(M(M(D,"economy"),"district"),"rules")>2'))
    anchor='namespace WFEconomy\n{\nnamespace\n{\nconst char* GoodIds[]='
    line='static Map line(int shift,int duration){'
    replay='''    if(!Has(E,"district")||n<1||n>60||t!=I(M(E,"district"),"shift")+n||
       !Equal(V(item).Data,V(line(t,n)).Data))return false;
    for(int x=t-n+1;x<=t;++x)if(!shift(E,x,trail363,line363))return false;
    return true;'''
    validate='''    const bool carried=Has(item,"rescue");
    auto book=M(E,"district");
    if(!Has(E,"district")||n<1||n>60||t!=I(book,"shift")+n||
        (carried&&(n!=1||!Type(item,"rescue",EJson::Object))))return false;
    auto expected=line(t,n);
    if(carried)Set(expected,"rescue",Get(item,"rescue"));
    if(!Equal(V(item).Data,V(expected).Data))return false;
    for(int x=t-n+1;x<=t;++x){
        if(!shift(E,x,trail363,line363))return false;
        if(!carried&&x%ZGRescue::Every==0&&I(book,"rules")==2&&lot(E)->Values.Num())return false;
    }
    return !carried||land(E,M(item,"rescue"));'''
    step='''    if(!District::shift(E,t))return false;
    auto rows=A(E,"ledger");int n=1;
    if(rows.Num()>0){'''
    post='''    if(!District::shift(E,t))return false;
    const auto cargo=District::lot(E);
    const bool carried=cargo->Values.Num()>0;
    if(carried&&!District::land(E,cargo))return false;
    auto rows=A(E,"ledger");int n=1;
    if(!carried&&rows.Num()>0){'''
    # In the remote quote bring the wire forward by the actual arrival only.
    # The morning stock and held space can both have changed since yesterday.
    bulletin='''-I(M(E,"charter"),"issued");
        }
    }
    for(int i=0;i<ZGRegion::Count;++i){
        x.Held[i]=now.Held[i];'''
    heard=bulletin.replace('    }\n    for(int i=0;', '''        if(I(M(book,"rescue"),"last")==now.Shift){
            x.Qty[MineParts]+=smaller(ZGRescue::Parts,space(x,MineParts));
            x.Qty[MineFood]+=smaller(ZGRescue::Food,space(x,MineFood));
        }
    }
    for(int i=0;''')
    reason="static FString idle(const State& x,int bin){"
    claim='if(x.Qty[source]==0)ship=BriefPort(source)+TEXT("暂无现货");'
    change('Economy.cpp',
        (anchor,unit('rescue407.h')+anchor),
        (line,unit('rescue407.inl')+line),
        (replay,validate),(step,post),
        ('I(prior,"count")<60){','I(prior,"count")<60&&!Has(prior,"rescue")){'),
        ('    rows.Add(V(District::line(t,n)).Data);Set(E,"ledger",rows);',
         '''    auto posted=District::line(t,n);
    if(carried)Set(posted,"rescue",cargo);
    rows.Add(V(posted).Data);Set(E,"ledger",rows);'''),
        ('if(I(book,"rules")!=1)return false;', 'if(I(book,"rules")!=1&&I(book,"rules")!=2)return false;'),
        ('if(I(book,"rules")!=1||!Has(wire,"asof"))return false;',
         'if((I(book,"rules")!=1&&I(book,"rules")!=2)||!Has(wire,"asof"))return false;'),
        (bulletin,heard),
        (reason,unit("rescue407_word.inl")+reason),
        (claim,'if(const FString boat=rescue(x,bin);!boat.IsEmpty())ship=boat;\n        else '+claim))
