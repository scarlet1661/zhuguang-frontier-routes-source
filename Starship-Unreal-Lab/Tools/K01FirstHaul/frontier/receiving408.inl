// A confirmed rescue is public information at the two receiving stores. Show
// available room after unloading. Keep yesterday's quote and timestamp as-is.
// Never modify the ledger's wire, which is also the seed for the next estimate.
static Map ReceivingWire408(const Map& E,const Map& book){
    const auto wire=M(book,"wire");
    const int now=I(book,"shift");
    if(B(book,"estimate")||now<1||I(M(book,"rescue"),"last")!=now||I(wire,"asof")>=now)return wire;
    const auto receipt=Clone(wire);
    const auto x=District::snapshot(E);
    for(auto i:{ZGRegion::MineParts,ZGRegion::MineFood}){
        auto bin=M(receipt,District::Stat[i]);
        Set(bin,"qty",x.Qty[i]);
        Set(bin,"free",ZGRegion::space(x,i));
        Set(bin,"due",x.Held[i]);
        Set(bin,"in",ZGRegion::inbound(x,i));
    }
    return receipt;
}
