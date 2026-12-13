// Put only a throwaway encoding on the existing asynchronous writer. At the
// arrival boundary the actual pilot still flies, sweeps the path, recalculates
// the order and commits under the normal generation lock. Any byte difference
// (look, braking, pause, drift, mail or cargo) discards this file automatically.
const double Aperture=P.EscapeSeconds+P.Route.Duration();
constexpr double Overlap=.137;
if(!Boundary&&P.RapidQuantum&&P.Smooth&&P.Smooth->RecordRules>=6&&From.Smooth&&From.Running&&
    From.Smooth->Mode==WFSmoothFlight::EMode::Auto&&Preview.State.Running&&!Preview.Blocked&&
    Encounter.IsEmpty()&&Session.StageRoute&&!Session.HasPilot()&&!Cargo.Busy()&&
    From.Elapsed<Aperture-Overlap&&Preview.State.Elapsed>=Aperture-Overlap&&
    StellarPending+Overlap<.999&&Manual.IsNearlyZero()&&FMath::IsNearlyZero(Vertical)){
    const auto DataCopy=Session.Data();
    if(!WFCold::Active(DataCopy)&&!Has(DataCopy,"lane_pending")&&!Has(DataCopy,"lane_order")&&
       In(S(DataCopy,"order_key"),{"relief","greenhouse","meadow_return","bulk"})){
        auto Predicted=Preview.State;
        for(int32 J=0;J<9 && Predicted.Elapsed<Aperture;++J){
            const auto Step=WFTransit::Pilot(P,Predicted,Delta,FVector3f::ZeroVector,External||Seated,Flight.PropulsionLimit,0.f);
            if(!Step.Valid||Step.Blocked||!Step.State.Running||Step.JustCompleted)break;
            Predicted=Step.State;
        }
        if(Predicted.Elapsed>=Aperture&&Predicted.Elapsed<Aperture+.03&&
            WFTransit::Context(P,Predicted)==P.Route.Destination){
            auto Sampled=Clone(DataCopy);
            auto Transfer=WFTransit::Record(P,Predicted);
            if(Transfer){
                Set(M(Sampled,"flight"),"stellar_transfer",Transfer);
                if(Has(M(Transfer,"motion"),"routeRate"))
                    Set(Sampled,"state_schema",FMath::Max(22,I(Sampled,"state_schema")));
                Session.StageRoute(Sampled);
            }
        }
    }
}
