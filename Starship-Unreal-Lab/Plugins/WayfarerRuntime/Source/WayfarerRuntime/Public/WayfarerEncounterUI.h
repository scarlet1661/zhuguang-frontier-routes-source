#pragma once
#include "WayfarerData.h"
class FWayfarerGameplay;

// MAIN242: read-only boundary for MAIN241. No encounter simulation, commands,
// persistence, effects or UI installation. The live game has no source yet.
namespace WFEncounterUI {
struct FContext {
    bool Paused=false, Modal=false, Terminal=false, ReadOnly=false, SaveFailed=false;
    FString RetryCommandId;
};
struct FSource {
    bool Available=false;
    WFData::Map Snapshot, Target, Response, Escape, Components, Repair, Holds, Result;
};
struct FSnapshot {
    WFData::Map Data;
    bool Available=false, Held=true, AllowEvents=false, AllowFX=false;
    bool SuppressOrdinaryFlight=false, TargetVisible=false, IntentVisible=false;
};
struct FEvent {
    FString Epoch;
    uint64 Sequence=0;
    FString Kind;
    WFData::Map Args;
    double Time=0;
};
// This cursor is a transient presentation consumer, not the durable journal.
// Rebase explicitly on load or view changes. Resume consumes held events without
// catch-up. Only events <= the producer's committed high-water mark are eligible.
struct FCursor {
    FString Epoch;
    uint64 Sequence=0;
    bool Ready=false;
    void Baseline(const FString& NewEpoch,uint64 CommittedSequence);
    TArray<FEvent> Consume(const FSnapshot& View,const FString& SourceEpoch,
        uint64 CommittedSequence,const TArray<FEvent>& Events);
};
WAYFARERRUNTIME_API FContext Context(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FSnapshot Read(const FSource& Source,const FContext& Context);
WAYFARERRUNTIME_API FSnapshot Read(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API bool CanRequestIntent(const FSnapshot& View,const FString& CommandId);
WAYFARERRUNTIME_API WFData::Map Audit(FWayfarerGameplay& G);
}
