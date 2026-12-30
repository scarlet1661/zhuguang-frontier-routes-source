"""T0107. Prewrite a local flight checkpoint. Keep the mandatory save and backup checks.

Based on ZG-DESK-129. Staging belongs to one flight, and verified file identities belong
to one profile. Travel, cargo and the envelope format retain their existing contracts.
"""


def install(change):
    change('Gameplay.cpp', (
        '''    if(Flight.State.StellarTransfer){ApproachHistory.Reset();TickStellar(Delta,Manual,Vertical);return;}
''',
        '''    if(Flight.State.StellarTransfer){ApproachHistory.Reset();TickStellar(Delta,Manual,Vertical);return;}
    // Local flight has a hard five-second checkpoint. Give the writer half a
    // second to get ahead of it. Only a completed swap earns a clock reset.
    constexpr float LeadAt=4.5f;
    if(Session.FinishLocalFlight()){
        Flight.Clock=FMath::Max(0.f,Flight.Clock-LeadAt);
    }else if(Flight.Clock<LeadAt && Flight.Clock+Delta>=LeadAt &&
             !Flight.ReadOnly && !Flight.SaveFailed && !ExitSaveFailed && Flight.State.Dock.IsEmpty()){
        Session.StageLocalFlight(Flight.State);
    }
'''))
    change('Session.h', (
        '''    void DiscardPilot(){RouteCandidate.Reset();''',
        '''    void StageLocalFlight(const FWayfarerFlightSnapshot& Sample);
    bool FinishLocalFlight();
    void DiscardPilot(){LocalFlightPending=false;RouteCandidate.Reset();'''), (
        '''    double RouteSlice=0.;''',
        '''    double RouteSlice=0.;
    bool LocalFlightPending=false;'''))
    change('Session.cpp', (
        '''bool FWayfarerSession::SaveFlight(const Map& Flight)
{
''',
        '''// The common staging writer owns the bytes, but an in-system checkpoint
// neither advances route time nor consumes a pending stellar transfer.
void FWayfarerSession::StageLocalFlight(const FWayfarerFlightSnapshot& Sample)
{
    if(ReadOnly || !State || !StageRoute || !RouteReady || !Persist || HasPilot() ||
       !Dock().IsEmpty() || !Sample.Dock.IsEmpty() || Sample.StellarTransfer || Sample.InterstellarTransfer ||
       Has(M(State,"flight"),"stellar_transfer") || Has(M(State,"flight"),"interstellar_transfer"))return;
    auto Next=Make();
    FJsonObject::Duplicate(State,Next); // private copy, without a JSON write/read cycle
    Set(Next,"flight",FlightData(Sample));
    if(!StageRoute(Next))return;
    RouteOrigin=State;
    RouteCandidate=MoveTemp(Next);
    LocalFlightPending=true;
}

bool FWayfarerSession::FinishLocalFlight()
{
    if(!LocalFlightPending)return false;
    // A receipt, a different profile or a successful commit supersedes this sample.
    if(ReadOnly || !RouteCandidate || State!=RouteOrigin || !RouteReady || !Persist){
        DiscardPilot();
        return false;
    }
    if(!RouteReady())return false;
    const bool Saved=Persist(RouteCandidate);
    if(Saved){
        // Live clocks can advance in place while the writer runs. Take just
        // the sampled flight and its matching view, preserving those clocks.
        auto Next=Make();
        Next->Values=State->Values;
        Set(Next,"flight",Get(RouteCandidate,"flight"));
        if(Has(RouteCandidate,"crew_view"))Set(Next,"crew_view",Get(RouteCandidate,"crew_view"));
        else Next->RemoveField(TEXT("crew_view"));
        State=MoveTemp(Next);
    }
    DiscardPilot();
    if(Saved)NotifyChanged();
    return Saved;
}

bool FWayfarerSession::SaveFlight(const Map& Flight)
{
    if(LocalFlightPending)DiscardPilot(); // Manual, five-second or docking save wins.
'''))
    change('SaveStore.h', (
        '''    FString FilePath,Token;''',
        '''    FString FilePath,Token;
    FString VerifiedPrimary,VerifiedRotation; // valid only for this store and this load'''), (
        '''    bool Attempt(const WFData::Map& State);''',
        '''    static WFData::Map Unpack(const FString& Text);
    bool Attempt(const WFData::Map& State,const FString& CheckedText);'''))
    change('SaveStore.cpp', (
        '''Map FWayfarerSaveStore::Decode(const FString& Text)\n{''',
        '''Map FWayfarerSaveStore::Decode(const FString& Text)\n{
    auto State=Unpack(Text);
    return State&&FWayfarerSession::Valid(State)?State:nullptr;
}

// Decode() validates immediately. A staged write runs these same two steps on
// successive game ticks. An unpacked map alone never authorizes a save.
Map FWayfarerSaveStore::Unpack(const FString& Text)
{'''), (
        '''if(!State||I(E,"version")!=EnvelopeVersion(State))return nullptr;return FWayfarerSession::Valid(State)?State:nullptr;''',
        '''if(!State||I(E,"version")!=EnvelopeVersion(State))return nullptr;return State;'''), (
        '''if(Attempt(State))return true;''',
        '''if(Attempt(State,CheckedText))return true;'''), (
        '''bool FWayfarerSaveStore::Attempt(const Map& State)''',
        '''bool FWayfarerSaveStore::Attempt(const Map& State,const FString& CheckedText)'''), (
        '''    FString Text=Encode(State);''',
        '''    FString Text=CheckedText.IsEmpty()?Encode(State):CheckedText;'''), (
        '''    Loaded=true;ReadOnly=false;''',
        '''    VerifiedPrimary.Empty();VerifiedRotation.Empty();
    Loaded=true;ReadOnly=false;'''), (
        '''    TFuture<EWrite> Task;''',
        '''    TFuture<EWrite> Task;
    enum class ECheck : uint8 { Ordinary, UnpackNext, ValidateNext, Verified, Invalid };
    Map Unpacked;
    ECheck Check=ECheck::Ordinary;
    bool Verified() const { return Check==ECheck::Verified; }'''), (
        '''        if(!Encoded.Equals(Text,ESearchCase::CaseSensitive))return false;''',
        '''        if(Filename.IsEmpty()||!Encoded.Equals(Text,ESearchCase::CaseSensitive))return false; // Each attempt consumes its own file.'''), (
        '''    RouteBytes=MakeShared<FWayfarerRouteBytes>(FilePath,Encode(Payload));''',
        '''    RouteBytes=MakeShared<FWayfarerRouteBytes>(FilePath,Encode(Payload));
    const auto Flight=M(Payload,"flight");
    if(Flight && S(Flight,"dock").IsEmpty() && !Has(Flight,"stellar_transfer") && !Has(Flight,"interstellar_transfer"))
        RouteBytes->Check=FWayfarerRouteBytes::ECheck::UnpackNext;'''), (
        '''    return RouteBytes.IsValid()&&RouteBytes->Task.IsReady();''',
        '''    if(!RouteBytes.IsValid())return false;
    // Only the game thread visits this state. The worker sees a byte array.
    // Decode on a separate tick, then require identical bytes on disk.
    using ECheck=FWayfarerRouteBytes::ECheck;
    switch(RouteBytes->Check){
    case ECheck::UnpackNext:
        RouteBytes->Unpacked=Unpack(RouteBytes->Encoded);
        RouteBytes->Check=RouteBytes->Unpacked?ECheck::ValidateNext:ECheck::Invalid;
        return false;
    case ECheck::ValidateNext:
        RouteBytes->Check=FWayfarerSession::Valid(RouteBytes->Unpacked)?ECheck::Verified:ECheck::Invalid;
        RouteBytes->Unpacked.Reset();
        return false;
    case ECheck::Invalid:return false;
    default:return RouteBytes->Task.IsReady();
    }'''), (
        '''    if(!Loaded||ReadOnly||!FWayfarerSession::Valid(State))return false;''',
        '''    if(!Loaded||ReadOnly||!State)return false;
    FString CheckedText;
    if(RouteBytes.IsValid() && RouteBytes->Verified())CheckedText=Encode(State);
    if((CheckedText.IsEmpty() || !RouteBytes->Encoded.Equals(CheckedText,ESearchCase::CaseSensitive)) &&
        !FWayfarerSession::Valid(State))return false;'''), (
        '''||!Decode(Staged))return false;''',
        '''||(!(Prepared&&RouteBytes->Verified())&&!Decode(Staged)))return false;'''), (
        '''bool OldValid=Exists&&Decode(OldText).IsValid();''',
        '''bool OldValid=Exists&&((!VerifiedPrimary.IsEmpty()&&Token==VerifiedPrimary)||Decode(OldText).IsValid());'''), (
        '''if(Actual!=Expected)return false;Token=Actual;LastError=0;''',
        '''if(Actual!=Expected)return false;Token=Actual;VerifiedPrimary=Actual;LastError=0;'''), (
        '''(Read(Rotation,Prior)&&!Future(Parse(Prior)))''',
        '''(Read(Rotation,Prior)&&((!VerifiedRotation.IsEmpty()&&Digest(Prior)==VerifiedRotation)||!Future(Parse(Prior))))'''), (
        '''上一份备份已单独保留。");
    }''',
        '''上一份备份已单独保留。");
    }else VerifiedRotation=Digest(OldText);'''))
    change('Economy.cpp', (
        '        const auto saved=Clone(snapshot);\n',
        '''        // ZG-DESK-129. The rows were compared above, nothing below reads them. A long ledger need not be copied for that.
        auto Rest129=Make();Rest129->Values=snapshot->Values;Rest129->RemoveField(TEXT("rows"));
        const auto saved=Clone(Rest129);
'''))
