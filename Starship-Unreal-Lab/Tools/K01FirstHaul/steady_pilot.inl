bool FWayfarerSession::PilotCurrent() const
{
    return HasPilot() && !ReadOnly && State==RouteOrigin
        && RouteBasis.Equals(Json(State),ESearchCase::CaseSensitive);
}

bool FWayfarerSession::StageStellarPilot(const Map& Proposed,double Consumed)
{
    if(HasPilot()||!StageRoute||!RouteReady)return false;
    return PilotStep(Proposed,Consumed,true);
}

bool FWayfarerSession::ConfirmPilot()
{
    if(!PilotCurrent()||!Valid(RouteCandidate)||!Persist||!Persist(RouteCandidate))return false;
    State=MoveTemp(RouteCandidate);
    DiscardPilot();
    NotifyChanged();
    return true;
}

bool FWayfarerSession::CommitStellarPilot(const Map& Proposed,double Consumed)
{
    DiscardPilot();
    return PilotStep(Proposed,Consumed,false);
}

bool FWayfarerSession::PilotStep(const Map& Proposed,double Consumed,bool Staging)