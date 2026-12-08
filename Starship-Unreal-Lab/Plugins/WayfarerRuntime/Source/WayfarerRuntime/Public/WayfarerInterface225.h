#pragma once
#include "WayfarerData.h"
#include "WayfarerNavigationGuide.h"
#include "WayfarerApproachFeedback.h"
class FWayfarerGameplay;
// ART-UI-01: read-only presentation. No clocks, actions or persistent data here.
namespace WFUI225
{
struct FSnapshot {
    bool EncounterOwnsHelm=false;
    FString Mode,ModeId,Situation,Next,Alert,TravelCaption,Block,Destination,DestinationType,Distance,Phase;
    FString ContractDestination,CurrentPort;
    double Heading=0;
    FString Propulsion,Cooling,Pump,Lighting,Limits,SystemSummary,Transfer,Ramp;
    FString NextId,AlertId;
    bool Docked=false,Quantum=false,Auto=false,Cold=false,Fault=false,Limited=false;
    bool DynamicVisible=false,SegmentAvailable=false;
    bool Interstellar=false,CanCancelInterstellar=false,InterstellarResumeRequired=false;
    bool HasApproachTrend=false;
    double SpeedChange=0,ClosingSpeed=0;
    FString TrendText() const;
    FString ClosingText() const;
    FString Segment=TEXT("none");
    double Speed=0,Pitch=0,Limit=0,Eta=-1,Progress=0,Offset=0,Temperature=0,Quality=0,Backup=0,LossIn=-1;
    int Units=0,Capacity=0,Free=0,Remaining=0;
    WFGuide::FSample Guide;
    WFApproach::FSample Approach;
    struct FBay {int Units=0,Capacity=0;bool Installed=false,Moving=false;};
    int BayCount=5;
    FBay Bays[5];
};
WAYFARERRUNTIME_API FString Copy(const FString& Id);
WAYFARERRUNTIME_API FString ShortText(const FString& Original);
WAYFARERRUNTIME_API FString Risk(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString RiskDetails(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Toast(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Metres(double Distance);
WAYFARERRUNTIME_API FSnapshot Read(const FWayfarerGameplay& G);
#if WITH_EDITOR
uint64 ProjectionReadsForAudit();
#endif
WAYFARERRUNTIME_API FString Semantic(const FSnapshot& S,int Screen);
WAYFARERRUNTIME_API FString RouteRow(const FString& Origin,const FString& Destination,bool RapidQuantum=false);
WAYFARERRUNTIME_API WFData::Map Audit(FWayfarerGameplay& G);
}
