    const auto ArrivedBytes=Read(F.Store->Path()),StateBefore=Json(F.D());
    const int WritesBefore=F.Writes;
    const auto YardView=WFYard::Inspect(F.D());
    if(!Check(TEXT("real damaged stopover: quote for the breached right engine only, without funds"),
        YardView.Available&&YardView.Damage.Num()==1&&YardView.Damage[0].Starboard&&
        YardView.Damage[0].Breached&&!YardView.Damage[0].Patched&&FMath::RoundToInt(YardView.Damage[0].Capacity*100)==67&&
        I(F.D(),"credits")==0&&YardView.PartForQuote(false)==WFYard::EPart::MissingOwn&&YardView.PartForQuote(true)==WFYard::EPart::Port))return Finish();
    Set(Stats,"yardPreview",Make({{"port",F.G->Session.Dock()},{"side","starboard_drive"},{"capacity",YardView.Damage[0].Capacity},
        {"cabinet",YardView.Cabinet},{"issued",YardView.Issued},{"portStock",YardView.PortStock},{"credits",I(F.D(),"credits")}}));
    for(const char* PortId:{"relay","mine_surface",""}){
        const auto Elsewhere=Clone(F.D());Set(M(Elsewhere,"flight"),"dock",PortId);
        Check(FString(TEXT("yard not offered away from haven: "))+Key(PortId),!WFYard::Inspect(Elsewhere).Available);
    }
    auto Legacy=FWayfarerSession::Initial();
    Check(TEXT("legacy healthy hull without a damage record remains healthy"),WFYard::Inspect(Legacy).Available&&WFYard::Inspect(Legacy).Damage.IsEmpty()&&!Has(Legacy,"ship_drive"));
    const auto Both=Clone(F.D()),Hull=M(Both,"ship_drive"),Supply=M(Both,"economy");
    Set(Hull,"port_drive",Make({{"capacity",.6942},{"breached",true},{"patched",true}}));
    Set(Supply,"repair_kits",1);
    const auto Two=WFYard::Inspect(Both);
    Check(TEXT("patched port and fresh starboard damage remain separate"),
        Two.Damage.Num()==2&&!Two.Damage[0].Starboard&&Two.Damage[0].Patched&&Two.Damage[1].Starboard&&!Two.Damage[1].Patched);
    Check(TEXT("cabinet source and issued source distinguished"),Two.PartForQuote(false)==WFYard::EPart::Cabinet);
    Set(Supply,"repair_kits",0);Set(Supply,"kit_issued",true);
    Check(TEXT("empty cabinet with issued part still permits own-part preview"),WFYard::Inspect(Both).PartForQuote(false)==WFYard::EPart::Issued);
    for(int Click=0;Click<8;++Click)WFYard::Inspect(F.D()).PartForQuote(Click%2==0);
    Check(TEXT("browsing both sources preserves durable save, inventory, balance, damage and ledger"),F.Writes==WritesBefore&&Read(F.Store->Path())==ArrivedBytes&&Json(F.D())==StateBefore);
