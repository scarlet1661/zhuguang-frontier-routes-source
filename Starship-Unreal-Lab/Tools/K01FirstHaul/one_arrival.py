"""Fold the last pilot step and adoption of local control into one durable record.
No coalescing for multiplayer, hazardous routes, manual, recovery or dock transactions.
"""
def install(read,write,unit,patch,version):
    f="WayfarerSession.h"
    s=patch(read(f),'bool CommitStellarPilot(const WFData::Map& Proposed,double Consumed);',
            'bool CommitStellarPilot(const WFData::Map& Proposed,double Consumed,bool Handover=false);')
    write(f,patch(s,'    bool PilotStep(const Map& Proposed,double Consumed,bool Staging);',
        '''    static bool AdoptApproach(const Map& D);
    bool PilotStep(const Map& Proposed,double Consumed,bool Staging,bool Handover=false);'''))
    f="WayfarerSessionStellar.cpp"
    s=patch(read(f),'::CommitStellarPilot(const Map& Proposed,double Consumed)',
            '::CommitStellarPilot(const Map& Proposed,double Consumed,bool Handover)')
    s=patch(s,'return PilotStep(Proposed,Consumed,false);','return PilotStep(Proposed,Consumed,false,Handover);')
    s=patch(s,'::PilotStep(const Map& Proposed,double Consumed,bool Staging)',
            '::PilotStep(const Map& Proposed,double Consumed,bool Staging,bool Handover)')
    key='bool FWayfarerSession::FinishStellarTransfer()'
    i=s.index(key)
    j=s.index('    // Commit first.',i)
    guard=s[s.index('WFTransit::FPlan Plan;',i):j].replace('M(M(State,','M(M(D,').replace('auto D=Clone(State);','')
    s=s[:i]+'''bool FWayfarerSession::AdoptApproach(const Map& D)
{
    '''+guard+'''    return true;
}

'''+key+'''
{
    if(ReadOnly||!State)return false;
    auto D=Clone(State);
    if(!AdoptApproach(D))return false;
'''+s[j:]
    i=s.index('    if(!Valid(D)||!Persist||!Persist(D))return false;',s.index('bool FWayfarerSession::PilotStep'))
    s=s[:i]+'''    // Do all validation on a private clone. Neither observers nor the last
    // autosave see a completed transit with an outstanding mode change.
    if(Handover&&(!Valid(D)||!AdoptApproach(D)))return false;
'''+s[i:]
    write(f,s)
    f='WayfarerFlight.h'
    s=patch(read(f),'private:', '''private:
    friend class FWayfarerGameplay;
    bool StartNavigation(bool Aboard,bool CargoBusy,const WFData::Map& Confirmed);''')
    write(f,s)
    f='WayfarerFlight.cpp'
    s=patch(read(f),'#include "WayfarerFlight.h"','#include "WayfarerFlight.h"\n#include "WayfarerSession.h"')
    entry='bool FWayfarerFlight::StartJourney(bool Aboard,bool CargoBusy)'
    s=patch(s,entry,entry+'''
{
    return StartNavigation(Aboard,CargoBusy,nullptr);
}
bool FWayfarerFlight::StartNavigation(bool Aboard,bool CargoBusy,const WFData::Map& Confirmed)''')
    s=patch(s,'''        if(!Checkpoint())return false;
        auto Offset=State.Position-Port(Destination);''',
    '''        // Only a just-committed, byte-equivalent undocked snapshot is reusable.
        // All other paths, including C / resume, take the existing checkpoint.
        const bool Same=Confirmed&&Persist&&State.SceneContext==Destination&&Distance()<350&&
            WFData::Equal(WFData::V(FWayfarerSession::FlightData(State)).Data,WFData::Get(Confirmed,"flight"));
        if(!Same&&!Checkpoint())return false;
        auto Offset=State.Position-Port(Destination);''')
    write(f,s)
    f='WayfarerGameplayStellar.cpp'
    s=patch(read(f),'    const bool Boundary=Preview.JustCompleted','    bool SingleArrival=false;\n    const bool Boundary=Preview.JustCompleted')
    k='if(!Session.CommitStellarPilot(WFTransit::Record(P,Preview.State),StellarPending)){StellarFailure();return;}'
    s=patch(s,k,'''SingleArrival=Session.StageRoute&&Preview.JustCompleted&&P.RapidQuantum&&P.Smooth&&P.Smooth->RecordRules>=6&&
                !Preview.Blocked&&!Interrupted&&From.Running&&From.Smooth&&From.Smooth->Mode==WFSmoothFlight::EMode::Auto&&
                Preview.State.Elapsed==P.Duration()&&Preview.State.Smooth&&Preview.State.Smooth->Mode==WFSmoothFlight::EMode::Finished&&
                Encounter.IsEmpty()&&!WFCold::Active(D)&&!Has(D,"lane_pending")&&!Has(D,"lane_order")&&!Session.FreeFlight()&&
                In(S(D,"order_key"),{"relief","greenhouse","meadow_return"})&&!Cargo.Busy();
            if(!Session.CommitStellarPilot(WFTransit::Record(P,Preview.State),StellarPending,SingleArrival)){StellarFailure();return;}''')
    s=patch(s,'if(!Session.FinishStellarTransfer())','if(!SingleArrival&&!Session.FinishStellarTransfer())')
    s=patch(s,'if(!Flight.StartJourney(true,false))StellarFailure();',
            'if(!Flight.StartNavigation(true,false,SingleArrival?Session.Data():WFData::Map{}))StellarFailure();')
    write(f,s)
