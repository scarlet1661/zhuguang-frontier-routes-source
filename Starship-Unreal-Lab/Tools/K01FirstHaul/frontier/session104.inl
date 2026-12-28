// ZG-DESK-104. A route the pilot has flown to its end by hand is closed with the place and the
// attitude the ship really has. The same change of record as AdoptApproach.
static bool ByHand104(const Map& D)
{
    WFTransit::FPlan Plan;WFTransit::FState Step;
    if(!WFTransit::Restore(M(M(D,"flight"),"stellar_transfer"),Plan,Step)||Step.Running||
       (Step.Smooth?Step.Smooth->Mode!=WFSmoothFlight::EMode::Manual:Step.Elapsed>=Plan.Duration())||
       WFTransit::Context(Plan,Step)!=Plan.Route.Destination)return false;
    auto Flight=FWayfarerSession::FlightFrom(D);Flight.StellarTransfer.Reset();Flight.SceneContext=Plan.Route.Destination;
    Flight.Position=FWayfarerFlight::Port(Flight.SceneContext)+FVector3f(WFStellar::Find(Flight.SceneContext)->Frame.ToLocal(WFTransit::Position(Plan,Step)));
    Flight.Pitch=Step.Pitch;Flight.Yaw=Step.Yaw;Flight.Roll=0.f;
    if(Step.Smooth){
        const FRotator R=WFSmoothFlight::Rotation(Plan,Step,Flight.SceneContext).Rotator();
        Flight.Pitch=FMath::DegreesToRadians(float(R.Pitch));Flight.Yaw=-FMath::DegreesToRadians(float(R.Yaw));Flight.Roll=FMath::DegreesToRadians(float(R.Roll));
    }
    Set(D,"flight",FWayfarerSession::FlightData(Flight));
    // Whoever was shaken off is behind the ship now, as after C.
    const auto Contact=M(M(D,"voyage"),"interception");
    if(S(Contact,"phase")==TEXT("await"))Set(Contact,"phase","resolved");
    return true;
}

