"""The occupied berth belongs to the public sector. Keep legacy yards and private cabins untouched."""
def fit(src,unit):
    a=src.index("struct Mill63:OrbitPier")
    b=src.index("// Range batches are rebuilt",a)
    old=src[a:b]
    body=old
    def rep(x,y):
        nonlocal body
        if body.count(x)!=1:raise ValueError("press 406: "+x[:84])
        body=body.replace(x,y)
    def replace_region(begin,end,replacement):
        first=body.index(begin);last=body.index(end,first)
        rep(body[first:last],replacement)
    # Remove the loop machinery from the selected source, not just from view.
    replace_region("        // Receiving boot:","    // --- outfeed","    }\n")
    replace_region("    void item(double u)","    // --- finished stock:","")
    replace_region("    // Shuttle at u = 0;","    // --- who built it:","")
    replace_region("    static constexpr double BeltZ=","    static double bench(","    static constexpr double Tower=34.46;\n")
    rep("struct Line63 {","struct Line63 {\n    int Shift=-1,Fed=0,Made=0,Kept=0;")
    rep("static void lineShell(",unit('transfer406.inl')+"\nstatic void lineShell(")
    rep("D.store();D.hoist();D.outfeed();","D.store();D.hoist();Transfer406(M).bed();")
    rep("box(Mark,u-BinW*.5,u+BinW*.5,v-.8,v,h,h+BinH);",
        "box(HardSteel,u-BinW*.5,u+BinW*.5,v-.8,v,h,h+BinH);")
    rep("box(Porcelain,u-.097,u+.097,v,v+.012,h+.191,h+.304);",
        "box(Mark,u-.097,u+.097,v,v+.012,h+.191,h+.304);")
    rep("    if(a)D.charge();\n","")
    rep("D.stock(F.stock());D.arm(F.form()==Line63::Full);","D.stock(F.stock());")
    rep("Strip,Lift,Cart;","Strip,Lift,Cart,Gates[6];")
    rep("    double Clock=0.;","    Cycle406 Cycle;")
    rep("return Live&&Now.form()==Line63::Working;","return Live&&!Held&&Cycle.on();")
    rep("for(const auto& R:Ram)Ok&=R.IsValid();","for(const auto& R:Ram)Ok&=R.IsValid();\n        for(const auto& G:Gates)Ok&=G.IsValid();")
    rep("!Live||f==Line63::Idle?.4f:f==Line63::Working?1.f:.8f;","!Live?.35f:runs()?1.f:f==Line63::Full?.60f:.76f;")
    replace_region("    void draw(const Line63& To","    static Metal Spare;",unit("transfer_run406.inl"))
    rep("L.Cart=Canvas(TEXT(\"SparesCart\"),false);","""L.Cart=Canvas(TEXT("SparesCart"),true);
    for(auto& G:L.Gates)G=Canvas(TEXT("SparesGuard"),true);""")
    rep("3.08,4.56),To=D.at((Mill63::Left+Mill63::Right)*.5,2.72,2.4);",
        "5.42,6.64),To=D.at((Mill63::Left+Mill63::Right)*.5-1.8,3.65,2.62);")
    rep("Bench->SetIntensity(Now.Online?6.8f*k:0.f);","Bench->SetIntensity(Now.Online?25.f*k:0.f);")
    rep("Lamp_->SetAttenuationRadius(410.f);","Lamp_->SetAttenuationRadius(845.f);")
    rep("    return true;\n}\nbool Refresh(",'''    if(WFData::Has(Report,"press")){
        const auto Batch=WFData::M(Report,"press");
        F.Shift=n(Report,"shift");F.Fed=n(Batch,"fed");
        F.Made=n(Batch,"made");F.Kept=n(Batch,"kept");
        F.Blocked|=WFData::B(Batch,"full");
    }
    return true;
}
bool Refresh(''')
    rep("    for(const auto& G:L->Gear)All.Add(G.Get());","    for(const auto& G:L->Gates)All.Add(G.Get());\n    for(const auto& G:L->Gear)All.Add(G.Get());")
    rep('{"ramZ",L->Ram[0]', '''{"shift406",int32(L->Now.Shift)},{"clock406",L->Cycle.Age},
        {"runs406",int32(L->Cycle.Played)},{"used406",int32(L->Now.Fed)},{"made406",int32(L->Now.Made)},
        {"private406",int32(L->Now.Kept)},{"onBed406",int32(L->Packed)},{"pans406",int32(L->Pans)},
        {"shelf406",int32(L->Goods>>19)},{"working406",L->Cycle.on()},
        {"rackGate406",L->Gates[5]->GetRelativeLocation().Z},{"cover406",L->Gates[2]->GetRelativeLocation().Z},
        {"lift406",L->Lift->GetRelativeLocation().Z},{"cartZ406",L->Cart->GetRelativeLocation().Z},
        {"beltZ406",L->Strip->GetRelativeLocation().Z},
        {"ramZ",L->Ram[0]''')
    return old,body

def install(change,read,unit):
    change('HangarSigns.cpp',fit(read('WayfarerHangarSigns.cpp'),unit))
    change('GameRuntime.cpp',('else Set(Body,"apronView",FString(TEXT("haven")));',
        'else {Set(Body,"apronView",FString(TEXT("haven")));Set(Body,"pressView",true);}'))
