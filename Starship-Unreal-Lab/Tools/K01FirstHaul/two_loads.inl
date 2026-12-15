// Give the two competing requests adjacency and a reason to choose.
// Keep other pickups local and fully selectable. Never advertise a
// shortage after a carrier has taken it, or price an unavailable trip.
bool PairedLoads(const TArray<Map>& Offers)const{
    const auto& SessionNow=Runtime->Game->Session;
    if(AwayOrders||SessionNow.Dock()!=TEXT("haven")||SessionNow.Stage()!=TEXT("available"))return false;
    const auto E=M(SessionNow.Data(),"economy");
    // The ledger is created on acceptance, not on browsing. Its first
    // quote is the one-shift balance supplied by Dispatch::shifts().
    if(!Has(E,"frontier")||!Has(E,"market"))return false;
    auto Customer=WFRegion::Customer(E);
    if(S(Customer,"phase")!=TEXT("shortage")||I(Customer,"remaining")<=0||B(Customer,"bookedSupply"))return false;
    int Mask=0;
    for(const auto& Offer:Offers){
        if(!B(Offer,"acceptable"))continue;
        if(S(Offer,"id")==TEXT("relief")&&S(Offer,"destination")==TEXT("relay"))Mask|=1;
        if(S(Offer,"id")==TEXT("greenhouse")&&I(Offer,"units")==8&&S(Offer,"destination")==TEXT("meadow"))Mask|=2;
    }
    return Mask==3;
}
TSharedRef<SWidget> BothPorts(const Map& Offer,bool Selected,const TArray<Map>& Offers){
    auto D=Runtime->Game->Session.Data(),E=M(D,"economy");
    const bool Relief=S(Offer,"id")==TEXT("relief");
    FString Need=Relief?WFEconomy::PortWatch(D,TEXT("relief"),TEXT("relay"),false):
        FString::Printf(TEXT("三号温室还缺 %d U 泵件。"),I(WFRegion::Customer(E),"remaining"));
    auto TextLine=SNew(SHorizontalBox);
    auto Note=WatchLabel(Need,17,Selected?WFBenchColor::Text:WFBenchColor::Secondary);
    Note->SetAutoWrapText(true);
    TextLine->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[Note];
    if(!Relief){
        const auto* Work=Offers.FindByPredicate([](const Map& Q){return S(Q,"id")==TEXT("relief");});
        if(Work){
            const int Penalty=I(M(*Work,"invoice"),"net")-I(M(Offer,"invoice"),"net");
            const int Spare=I(Offer,"freeAfter")-I(*Work,"freeAfter");
            if(Spare>0&&Penalty>0){
                auto Difference=FString::Printf(TEXT("比远望多留 %d U，少收 %d CR"),Spare,Penalty);
                TextLine->AddSlot().AutoWidth().Padding(12,0,0,0).VAlign(VAlign_Center)
                    [WatchLabel(Difference,16,WFBenchColor::Amber)];
            }
        }
    }
    auto Box=SNew(SVerticalBox);
    Box->AddSlot().AutoHeight()[OfferColumns(Offer,Selected,false)];
    Box->AddSlot().AutoHeight().Padding(16,0,16,14)[TextLine];
    return Box;
}
