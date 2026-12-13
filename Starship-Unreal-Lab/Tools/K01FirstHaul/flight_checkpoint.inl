    const bool Boundary=Preview.JustCompleted||WFTransit::Context(P,Preview.State)!=WFTransit::Context(P,Before);
    if(StellarPending>=1.||Boundary){
        // Keep handling, route transitions, interruptions, special cargo and
        // changes to an order synchronous. Only steady local legs are buffered.
        const auto& D=Session.Data();
        const bool Steady=!Boundary && !Preview.Blocked && !Interrupted && From.Running && Preview.State.Running
            && Encounter.IsEmpty() && !WFCold::Active(D) && !Has(D,"lane_pending") && !Has(D,"lane_order")
            && In(S(D,"order_key"),{"relief","greenhouse","meadow_return"}) && !Cargo.Busy();
        if(Session.HasPilot() && (!Steady||!Session.PilotCurrent()))Session.DiscardPilot();
        if(Steady && !Session.HasPilot())Session.StageStellarPilot(WFTransit::Record(P,Preview.State),StellarPending);
        if(Session.HasPilot()){
            const double Slice=Session.StagedSeconds();
            // The visible motion can advance while the pending file flushes.
            // The authoritative step stays put until readback and atomic swap.
            if(Session.RouteReady()||StellarPending-Slice>=.08){
                if(!Session.ConfirmPilot()){StellarFailure();return;}
                StellarPending=FMath::Max(0.,StellarPending-Slice);
                HasStellarPreview=StellarPending>0.;
                Flight.State=FWayfarerSession::FlightFrom(Session.Data());
            }
        }else{
            if(!Session.CommitStellarPilot(WFTransit::Record(P,Preview.State),StellarPending)){StellarFailure();return;}
            StellarPending=0;HasStellarPreview=false;Flight.State=FWayfarerSession::FlightFrom(Session.Data());
        }
    }