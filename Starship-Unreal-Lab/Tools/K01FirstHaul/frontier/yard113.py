"""T0038: a port that has just taken a lot has less room for the next one, whichever port it is.
Until now only Haven, Relay and Meadow counted what lay in their yards. The two surface ports and the three outposts took
general freight without end, so the best line of the first trip stayed the best for good. The refusal now says how many
shifts the pilot would wait. Also: the direct food haul from the farm to the mine could be chosen but hardly ever signed.
Admission only. Nothing new is saved, fees, prices and stocks stay as they are, and older ledgers replay as before."""


def install(change,read,unit):
    change("Economy.cpp",
        ('static bool reserve(const Map& E,const Map& terms){\n    if(!WFCatalog::ValidSnapshot(terms)||!Has(E,"dispatch")',
         unit("yard113.inl")+'static bool reserve(const Map& E,const Map& terms){\n    if(!WFCatalog::ValidSnapshot(terms)||!Has(E,"dispatch")'),
        ('    if(WFFleet::Model(E)!=TEXT("kestrel_k01") || Dispatch::room(E,order,port,units))return {};\n',
         '    if(WFFleet::Model(E)!=TEXT("kestrel_k01"))return {};\n'
         '    const int wait=Dispatch::outpost(E,order,port)?Dispatch::until(E,order,port,units):-1;\n'
         '    if(!wait||(wait<0&&Dispatch::room(E,order,port,units)))return {};\n'),
        ('    return PortName(port)+TEXT("的接货位不足，等用掉一批再来。");\n',
         '    if(Has(E,"district")&&order!=TEXT("greenhouse"))\n'
         '        return PortName(port)+FString::Printf(TEXT("的接货位不足，约 %d 班后能收。"),\n'
         '            wait<0?Dispatch::until(E,order,port,units):wait);\n'
         '    return PortName(port)+TEXT("的接货位不足，等用掉一批再来。");\n'),
        # The farm books its half of the haul first, and the mine then counted that same lot as somebody else's.
        ('    auto x=District::snapshot(E);\n    const int available=ZGRegion::space(x,i);\n    if(available>=need)return {};\n',
         '    auto x=District::snapshot(E);\n'
         '    // The farm has already booked its half of this very haul when the mine checks its own.\n'
         '    const auto half=M(M(E,"agriculture"),"booking");\n'
         '    if(order==TEXT("mine_food")&&S(half,"order")==order&&M(M(E,"mining"),"booking")->Values.IsEmpty())\n'
         '        x.Held[i]=FMath::Max(0,x.Held[i]-I(half,"qty"));\n'
         '    const int available=ZGRegion::space(x,i);\n    if(available>=need)return {};\n'))
