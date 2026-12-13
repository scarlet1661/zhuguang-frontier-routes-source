"""Hide regular en-route temp-file I/O behind the existing visual preview.
Never advance the durable state or dispatch a session change before the
original Store validates and atomically accepts the candidate.
"""

def install(read,write,unit,patch):
    name='WayfarerSaveStore.h'
    s=patch(read(name),'    bool ReadOnly=false;','''    bool StageRoute(const WFData::Map& Payload);
    bool RouteReady() const;
    bool ReadOnly=false;''')
    write(name,patch(s,'    FString FilePath,Token;','''    TSharedPtr<struct FWayfarerRouteBytes> RouteBytes;
    FString FilePath,Token;'''))

    name='WayfarerSaveStore.cpp'
    s=patch(read(name),'#include "WayfarerSaveStore.h"','#include "WayfarerSaveStore.h"\n#include "Async/Async.h"')
    k='bool FWayfarerSaveStore::Persist(const Map& State)\n{'
    s=patch(s,k,unit('pending_route.inl')+'\n'+k+'''
    ON_SCOPE_EXIT { RouteBytes.Reset(); };''')
    start=s.index('    ON_SCOPE_EXIT{IFileManager::Get().Delete(*Pending,')
    end=s.index('    FString Staged;',start)
    orig=s[s.index('    FTCHARToUTF8 Bytes(*Text);HANDLE File=',start):end]
    s=s[:start]+'''    const bool Prepared=RouteBytes.IsValid() && RouteBytes->Claim(Text,Pending);
    ON_SCOPE_EXIT{IFileManager::Get().Delete(*Pending,false,true,true);};
    if(!Prepared){
'''+''.join('    '+x for x in orig.splitlines(keepends=True))+'''    }
'''+s[end:]
    write(name,patch(s,'!Read(Pending,Staged)||!Decode(Staged)',
                  '!Read(Pending,Staged)||!Staged.Equals(Text,ESearchCase::CaseSensitive)||!Decode(Staged)'))

    name='WayfarerSession.h'
    s=patch(read(name),'    bool CommitStellarPilot(','''    // Only the runtime of a local, standalone game supplies a staging writer.
    TFunction<bool(const Map&)> StageRoute;
    TFunction<bool()> RouteReady;
    bool StageStellarPilot(const Map& Proposed,double Consumed);
    bool ConfirmPilot();
    void DiscardPilot(){RouteCandidate.Reset();RouteOrigin.Reset();RouteBasis.Empty();RouteSlice=0.;}
    bool HasPilot() const {return RouteCandidate.IsValid();}
    bool IsPilot(const Map& D) const {return RouteCandidate.IsValid()&&RouteCandidate==D;}
    bool PilotCurrent() const;
    double StagedSeconds() const {return RouteSlice;}
    bool CommitStellarPilot(''')
    write(name,patch(s,'    Map State;','''    bool PilotStep(const Map& Proposed,double Consumed,bool Staging);
    Map RouteCandidate,RouteOrigin;
    FString RouteBasis;
    double RouteSlice=0.;
    Map State;'''))
    name='WayfarerSessionStellar.cpp'
    s=patch(read(name),'bool FWayfarerSession::CommitStellarPilot(const Map& Proposed,double Consumed)',unit('steady_pilot.inl').rstrip())
    k='    for(const auto& Note:Notes)Journal(D,Note);\n    if(!Valid(D)||!Persist||!Persist(D))return false;'
    start=s.index(k,s.index('bool FWayfarerSession::PilotStep'))
    s=s[:start]+'''    if(Staging){
        if(!Notes.IsEmpty()||!Valid(D)||!StageRoute(D))return false;
        RouteCandidate=MoveTemp(D);RouteOrigin=State;RouteBasis=Json(State);RouteSlice=Consumed;
        return true;
    }
'''+s[start:]
    write(name,s)

    name='WayfarerGameplayStellar.cpp'
    s=read(name)
    for func in ('StellarFailure','CheckpointNavigation'):
        key='bool FWayfarerGameplay::'+func+'()\n{'
        s=patch(s,key,key+'\n    Session.DiscardPilot();')
    start=s.index('    if(StellarPending>=1.||Preview.JustCompleted')
    end=s.index('    if(WFSecurity::Phase(Session.Data())!=Encounter)',start)
    write(name,s[:start]+unit('flight_checkpoint.inl')+s[end:])

    name='WayfarerGameRuntime.cpp'
    s=patch(read(name),'const auto Payload=Game&&Game->Started&&IsValid(Player)&&!PursuitPractice.IsSet()',
            'const auto Payload=Game&&Game->Started&&IsValid(Player)&&!PursuitPractice.IsSet()&&!Game->Session.IsPilot(State)')
    k='    Stations->UpdateSurfaceSigns(Game->Session.Data());'
    pos=s.index(k,s.index('Game->Session.ReadOnly=Save->ReadOnly'))
    write(name,s[:pos]+'''    // A delayed save contains the seat and look at the sampled position,
    // never the player's later camera pose. Only temp bytes leave this thread.
    if(!IsRunningCommandlet()&&!WFPackageAudit::Requested()&&FixtureDirectory.IsEmpty()){
        Game->Session.StageRoute=[this](const Map& D){
            if(!IsValid(Player)||PursuitPractice.IsSet()||Game->Cargo.Busy()||Game->Cargo.Handling(D))return false;
            const auto Snapshot=FWayfarerSessionView::ForCheckpoint(*Player,D,Game->Session.Data());
            if(Snapshot!=D){
                if(Has(Snapshot,"crew_view"))Set(D,"crew_view",Get(Snapshot,"crew_view"));
                else D->RemoveField(TEXT("crew_view"));
            }
            return Save->StageRoute(D);
        };
        Game->Session.RouteReady=[this](){return Save->RouteReady();};
    }
'''+s[pos:])
