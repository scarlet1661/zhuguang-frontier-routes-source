#pragma once
#include "WayfarerData.h"
#include "WayfarerEngineer.h"
class FWayfarerGameplay;
namespace WFUI225 { struct FSnapshot; }
namespace WFRepair
{
// Recovery capability is derived from the committed campaign, never saved separately.
enum class ERecovery { None,Reset,Replace,FieldPatch,Yard };
struct FDriveAssessment
{
    double Capacity=1.;
    bool Breached=false,Patched=false;
    FString Actor,Phase,MaterialSource;
    bool NeedsYard() const {return Capacity<1.||Breached;}
    bool CanFieldPatch() const {return Breached&&!Patched&&Capacity<1.;}
    ERecovery Recovery() const {return CanFieldPatch()?ERecovery::FieldPatch:NeedsYard()?ERecovery::Yard:ERecovery::None;}
};
WAYFARERRUNTIME_API FDriveAssessment Drive(const WFData::Map& D,bool Starboard);
struct FRepairPlan
{
    ERecovery Recovery=ERecovery::None;
    bool FaultActive=false,Legacy=false;
    int32 StepIndex=-1;
    FString EventId=TEXT("none"),ResponseId,CanonicalActionId,TargetStationId,Owner=TEXT("none"),PromptKind=TEXT("none");
};
WAYFARERRUNTIME_API FRepairPlan Resolve(const WFData::Map& D);
WAYFARERRUNTIME_API FString Station(const FString& Action);
WAYFARERRUNTIME_API double Duration(const FString& Action); // 0 means unknown, not a running task.
WAYFARERRUNTIME_API bool TakesOver(const FString& Action);
WAYFARERRUNTIME_API bool StepChanged(const WFData::Map& Before,const WFData::Map& After);

// Session-owned, bounded, transient events. Never serialized into the save.
class WAYFARERRUNTIME_API FEvents
{
public:
    void Baseline(const WFData::Map& D);
    void Observe(const WFData::Map& D,const FString& Actor=TEXT("system"),const FString& Action=FString(),const FString& Text=FString());
    void Failed(const FString& Actor,const FString& Action,const FString& Command,const FString& Kind);
    void ClearFailure(const FString& Actor);
    void RetryRequested(const FString& Text);
    void CommandCommitted(const FString& Command,const FString& Text);
    WFData::Map Failure(const FString& Actor) const;
    WFData::List Since(uint64 Sequence) const;
    uint64 Sequence() const {return Serial;}
private:
    FGuid Epoch=FGuid::NewGuid();
    uint64 Serial=0,VoyageEpoch=0,FaultOrdinal=0,Episode=0;
    bool Ready=false,LastFault=false,LastBackup=false,LastHot=false,LastHeld=false;
    int32 LastSerial=0; FString LastEvent,LastDock,Wait;
    WFData::Map FaultKey;
    WFData::List Queue;
    TMap<FString,WFData::Map> Failures;
    void Emit(const FString& Id,const FString& Actor,const FString& Action,const FString& Reason,const FString& Result,const FString& Policy,const FString& Text,uint64 EpisodeId=0);
};
}
namespace WFRepairUI
{
struct FEngineerTelemetry {bool Known=false;WFEngineer::FAttendance Attendance;};
struct FRepairPresentationSnapshot
{
    WFData::Map Plan,Engineer,Next,Alert,Card;
    uint64 EventSequence=0;
};
WAYFARERRUNTIME_API WFData::Map Action(const FWayfarerGameplay& G,const FString& Id,const FString& At,int32 Key=0);
WAYFARERRUNTIME_API FRepairPresentationSnapshot Read(const FWayfarerGameplay& G,const FEngineerTelemetry& Telemetry);
WAYFARERRUNTIME_API FRepairPresentationSnapshot Read(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FRepairPresentationSnapshot Read(const FWayfarerGameplay& G,const FEngineerTelemetry& Telemetry,const WFUI225::FSnapshot& Base);
}
