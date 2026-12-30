"""Station sheets are projections of reconciled receipts, never save flags."""
def install(change, read, unit):
    parcel='namespace ZGIntake434 {\nstruct Parcel {'
    journal='struct Journal {\n    bool Open=false;'
    for target in ('ClientHUD.cpp','Economy.cpp'):
        change(target,(parcel,unit('handover446.inl')+parcel),
               (journal,journal+'\n    ZGKeeper446::Log Partners;'))
    slip='notes.add(ZGIntake434::Pilot,port,label,id,turn,line,begin,end,after-racked,after,need);'
    landed='const auto landed434=x;'
    company='const int slot434=ZGRegion::Roads[book363.Source].To;'
    finish='fresh363.Source=Clone(src);'
    change('Economy.cpp',
        (slip,slip+'''
    const auto last446=M(Dispatch::log(E),"last");
    const bool done446=sale?(I(item,"shipment")<0||I(M(M(E,"district"),"transfer"),"qty")==end)
                            :(S(last446,"id")==id&&I(last446,"total")==end);
    notes.Partners.personal(port,order,label,sale,begin,end,turn,line,done446);'''),
        (landed,landed+'''
    if(logging434&&Has(E,"charter"))trail363->Intake.Partners.miss(Partner::read(E),requested);'''),
        (company,company+'''
            trail363->Intake.Partners.company(slot434,book363.Freight,requested,line363,I(M(E,"charter"),"rate")>0);'''),
        (finish,'''if(fresh363.Intake.Open&&Has(e,"dispatch")){
        const auto window446=Dispatch::NurseryWindow(e);
        auto& report446=fresh363.Intake.Partners;
        report446.Room=window446.FreeFood;report446.CanCut=window446.Produce;
        report446.Pending=window446.PendingFood;report446.Filter=I(Dispatch::farm(e),"parts");
    }
    '''+finish))
    orders='void Orders299(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){'
    groups='auto Groups=SNew(SHorizontalBox);\n            for(bool Away:{false,true}){'
    local='[this,Away](){AwayOrders=Away;Rebuild();},true,AwayOrders==Away,false,false,EBenchControl::Tab)'
    tabs='Mid->AddSlot().AutoHeight().Padding(0,1,0,14)[Groups];'
    change('Workbench298.inl',
        (orders,unit('contact446.inl')+orders),
        (groups,'''const auto port446=G.Session.Dock();
            const bool local446=Has(E,"dispatch")&&Has(E,"district")&&In(port446,{"meadow","mine_surface"})&&!WFLane::SharedFreightEnabled();
            const bool mine446=port446==TEXT("mine_surface");
            const bool shown446=local446&&Folio==TEXT("contact446");
            '''+groups),
        (local,'[this,Away](){if(Folio==TEXT("contact446"))FoldDesk();AwayOrders=Away;Rebuild();},true,!shown446&&AwayOrders==Away,false,false,EBenchControl::Tab)'),
        (tabs,'''if(local446)Groups->AddSlot().AutoWidth()[BenchButton(TEXT("orders:contact446"),Keeper446(mine446),
                [this](){AwayOrders=false;Folio=TEXT("contact446");Rebuild();},true,shown446,false,false,EBenchControl::Tab)];
            '''+tabs+'''
            if(shown446){ShiftBook446(Mid,Detail,D,mine446);return;}'''))
    change('ViewTrade.cpp',('林禾：首批收成已送抵启明港，合作完成。关系：稳定合作。','首批收成回运已结算。'))
