// Port control clears an approach corridor around the original certified line.
// Metres in the destination frame. The hull stays on that line at both handovers.
static FVector3d ApproachTraverse(const FPath& Path){
    const auto& F=WFStellar::Find(Path.Legacy.Route.Destination)->Frame;
    if(Path.Legacy.Route.Destination==TEXT("relay"))
        return -378.*F.Right+68.*F.Up;
    if(Path.Legacy.Route.Destination==TEXT("meadow"))
        return 264.*F.Right+106.*F.Up;
    return -212.*F.Right-84.*F.Up;
}
bool CanUseHarbourLane(const FPath& Path){
    const auto& L=Path.Legacy;
    if(!Path.Valid || !L.RapidQuantum || L.ManualEntry || Path.Pieces.Num()<3 ||
       !In(L.Route.Origin,{"haven","relay","meadow"}) ||
       !In(L.Route.Destination,{"haven","relay","meadow"}) ||
       Path.HullRadiusMetres>24.)return false;
    const FPiece& Final=Path.Pieces.Last();
    const auto& F=WFStellar::Find(L.Route.Destination)->Frame;
    // The centre curve is monotone with no incoming/outgoing lateral velocity.
    // For a changed gate, body layout or end point use the existing route.
    if(!FMath::IsNearlyEqual(Final.Seconds,20.,.0001) ||
       !F.ToLocal(Final.Origin+Final.P[0]).Equals({0.,0.,-50000.},.02) ||
       !F.ToLocal(Final.Origin+Final.P[5]).Equals({0.,0.,-300.},.02))return false;
    int Leaves=0;
    return Safe(Final,false,Path.HullRadiusMetres+ApproachTraverse(Path).Size(),Leaves);
}
// A fifth-degree rise followed by a fifth-degree descent. The transversal
// offset, its velocity and acceleration vanish at both ends. The same
// scalar drives the recorded and live paths, including manual recapture.
static void ApproachSweep(const FPath& Path,FSample& State,double t,double H){
    constexpr double Apex=.49;
    const double D=(t<Apex?Apex:Apex-1.);
    const double u=(t<Apex?t:t-1.)/D;
    const FVector3d V=ApproachTraverse(Path);
    const double SP=1./(D*H);
    State.Position+=V*Ease(u);
    State.Velocity+=V*(30.*u*u*(1.-u)*(1.-u)*SP);
    State.Acceleration+=V*(60.*u*(1.-u)*(1.-2.*u)*SP*SP);
}
