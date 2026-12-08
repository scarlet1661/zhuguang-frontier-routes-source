#pragma once
#include "WayfarerData.h"
#include "WayfarerNavigationGuide.h"
class FWayfarerFlight;

namespace WFApproach
{
struct FSample
{
    bool Valid=false,NearPort=false;
    FString Port,Advice;
    FString AdviceId=TEXT("none");
    double ForwardSpeed=0,BrakeMetres=0;
    FVector3f BerthOffset=FVector3f::ZeroVector;
    bool StationBerth=false,OffCentre=false;
    int8 OffsetSide=0; // pilot's left (-1), right (+1), or no meaningful left/right
    WFGuide::FSample Alignment;
    bool BrakeAdvised() const {return AdviceId==TEXT("brake")||AdviceId==TEXT("brake_vertical");}
    FString CrossTrackText() const;
};
// Local manual-flight telemetry only. Never authorizes docking or clearance.
WAYFARERRUNTIME_API FSample Read(const FWayfarerFlight& Flight,bool BoardingStowed);
WAYFARERRUNTIME_API FString Text(const FSample& Sample);
WAYFARERRUNTIME_API WFData::Map Audit();
}
