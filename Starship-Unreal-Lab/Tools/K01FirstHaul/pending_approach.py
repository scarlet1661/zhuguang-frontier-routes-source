"""Speculate only the disk work for the fixed port exit while the ship is still moving.
No effect until PilotStep validates the actual route and commits identical bytes in the
normal store. Any player or economy change naturally invalidates the speculative file.
"""
def install(read,write,unit,patch,version):
    src='WayfarerGameplayStellar.cpp'
    s=read(src)
    # Derive the shadow pose from exactly the code that defines local approach.
    code=read('WayfarerSessionStellar.cpp')
    i=code.index('    auto Flight=FlightFrom(D);Flight.StellarTransfer.Reset();',code.index('bool FWayfarerSession::AdoptApproach'))
    j=code.index('    return true;',i)
    pose=code[i:j].replace('Flight.', 'Future.').replace('auto Flight=FlightFrom(D)','auto Future=FWayfarerSession::FlightFrom(D)').replace('FlightData(Flight)','FWayfarerSession::FlightData(Future)')
    eligible=s.split("SingleArrival=",2)[2].split(';',1)[0]
    assert 'P.RapidQuantum' in eligible
    k='    if(StellarPending>=1.||Boundary){'
    s=patch(s,k,'''    constexpr double Lead=.245;
    if(!Boundary&&StellarPending<1.&&!Session.HasPilot()&&P.Duration()-From.Elapsed>Lead&&
       P.Duration()-Preview.State.Elapsed<=Lead&&P.Duration()-Preview.State.Elapsed>.06&&Session.StageRoute&&
       P.RapidQuantum&&P.Smooth&&P.Smooth->RecordRules>=6&&From.Smooth&&From.Running&&
       From.Smooth->Mode==WFSmoothFlight::EMode::Auto&&Preview.State.Running&&Encounter.IsEmpty()&&
       !Preview.Blocked&&!Session.FreeFlight()&&!Cargo.Busy()){
        const auto& Source=Session.Data();
        if(!WFCold::Active(Source)&&!Has(Source,"lane_pending")&&!Has(Source,"lane_order")&&
           In(S(Source,"order_key"),{"relief","greenhouse","meadow_return"})){
            const auto& Plan=P;
            auto D=Clone(Source);
'''+''.join('        '+line for line in pose.splitlines(keepends=True))+'''            // StageRoute is safe to decline. Promotion always uses the real commit's
            // fresh encoding and the live file generation check in the save store.
            Session.StageRoute(D);
        }
    }
'''+k)
    write(src,s)
