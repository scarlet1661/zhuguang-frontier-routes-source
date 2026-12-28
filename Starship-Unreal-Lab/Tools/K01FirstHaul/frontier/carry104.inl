// ZG-DESK-104. Out of the port the route's own controller has the helm. It used to begin with the
// speed along the bow only. Give it what the ship really does: every direction, and the bank.
static bool Carry104(const WFTransit::FPlan& P,WFTransit::FState& S0,const FWayfarerFlightSnapshot& Pose,FVector3f Way)
{
    const auto* Place=WFStellar::Find(P.Route.Origin);
    if(!Place||!S0.Smooth)return false;
    const auto& F=Place->Frame;
    const auto Out=[&](FVector U){return FVector3d(F.Right*U.Y+F.Up*U.Z-F.Back*U.X);};
    const FQuat Q=Pose.Rotation();
    const FVector3d V=F.Right*double(Way.X)+F.Up*double(Way.Y)+F.Back*double(Way.Z);
    return WFSmoothFlight::AdoptManual(P,S0,S0.Smooth->Position,V.GetClampedToMaxSize(180.),
        FRotationMatrix::MakeFromXZ(Out(Q.GetAxisX()),Out(Q.GetAxisZ())).ToQuat(),S0.Elapsed);
}
static bool Follow104(FWayfarerGameplay& G,FHelm104 Helm104,WFTransit::FState& Preview,bool& HasPreview,double& Pending,bool Auto)
{
    auto& Flight=G.Flight;
    const auto Pose=Flight.State;
    const FVector3f Way=Helm104.Velocity104()+Helm104.Drift104;
    if(!G.Session.BeginStellarTransfer(Pose,Flight.OriginPort,true,Flight.Speed))return false;
    Flight.State=FWayfarerSession::FlightFrom(G.Session.Data());
    WFTransit::FPlan P;WFTransit::FState S0;
    if(WFTransit::Restore(Flight.State.StellarTransfer,P,S0)&&Carry104(P,S0,Pose,Way)){
        // Committed with the next step like any other motion on the route.
        Preview=S0;HasPreview=true;Pending=1.e-6;
    }
    Flight.Speed=S0.Speed;Helm104.DockMotionDirection=Helm104.Drift104=FVector3f::ZeroVector;
    if(!Auto)return true;
    if(!G.CheckpointNavigation()||!G.Session.SetStellarRunning(true))return false;
    Flight.State=FWayfarerSession::FlightFrom(G.Session.Data());
    return true;
}
