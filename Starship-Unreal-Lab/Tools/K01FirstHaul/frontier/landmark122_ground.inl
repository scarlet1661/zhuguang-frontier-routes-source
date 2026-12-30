// ZG-DESK-122. The land built round a surface port ends 11.2 km from its pad (Catchment::Range). From there on the
// planet itself is the ground, at the level WFWorldReference draws it. The ship's origin stays above the highest
// foundation of WFPlanetSurface, so the seat is over ground in any attitude. A ship recorded lower can only climb.
static bool OverGround122(const FString& Near,FVector3d From,FVector3d To)
{
    if(const auto* Port=WFCatalog::IsSurface(Near)?WFStellar::Find(Near):nullptr){
        const auto At=Port->Frame.ToLocal(To);
        if(FMath::Max(FMath::Abs(At.X),FMath::Abs(At.Z))<11200.)return true;
    }
    for(const auto& Body:WFPlanetSurface::Bodies()){
        const double Was=(From-Body.Center).Size(),Is=(To-Body.Center).Size();
        if(Is<Body.RadiusMetres+1006.&&Is<Was-.0001)return false;
    }
    return true;
}
// That holds for a hand on the helm. The autopilot flies a straight line home, which far out may cut the curve of the
// planet, and C has to bring the ship back from everywhere.
static bool OverGround122(const FString& Near,const WFTransit::FState& Step,FVector3d From,FVector3d To)
{
    return (Step.Smooth&&Step.Smooth->Mode==WFSmoothFlight::EMode::Rejoin)||OverGround122(Near,From,To);
}
static bool OverGround122(const FWayfarerFlightSnapshot& From,const FWayfarerFlightSnapshot& To)
{
    const auto* Port=WFCatalog::IsSurface(To.SceneContext)?WFStellar::Find(To.SceneContext):nullptr;
    if(!Port)return true;
    const auto At=[&](const FWayfarerFlightSnapshot& S){return Port->Frame.ToSystem(FVector3d(S.Position)-FVector3d(FWayfarerFlight::Port(Port->Id)));};
    return OverGround122(Port->Id,At(From),At(To));
}
