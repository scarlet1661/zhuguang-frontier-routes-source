// ZG-DESK-112. How a ship answers the stick, 1 is the bare hull with an empty hold. The masses are
// those of the outfit bench (ZGBus::Assembly::Response), and for an empty hold so is the result. What
// stands in the hold counts, own goods and signed freight alike, and it makes the ship slower.
namespace WFDrive112 {
float Grade(const Map& Economy,int32 Aboard)
{
    constexpr double Hull=18000.,Unit=180.; // kg
    const auto Fit=ZGBus::evaluate(WFEconomy::Switchgear(Economy),0,false);
    return float((Fit.has(ZGBus::Trim)?1.28:1.)*Hull/(Hull+Unit*Aboard+Fit.Mass));
}
static float Grade(const FWayfarerGameplay& G)
{
    int32 Aboard=0;
    for(int32 J=0;J<G.Cargo.Visible.Num();++J)Aboard+=G.Cargo.BayUnitsOnBoard(J);
    return Grade(M(G.Session.Data(),"economy"),Aboard);
}
}