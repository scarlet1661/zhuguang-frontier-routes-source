#pragma once
#include "WayfarerStellarTransit.h"

// Read-only instrument data. Distances use metres, angles use degrees relative
// to the ship (not the camera). A bearing is never a collision clearance.
namespace WFGuide
{
struct FSample
{
    bool Valid=false;
    FString Kind;
    double Distance=0,RightDegrees=0,UpDegrees=0;
};
FSample Bearing(const FString& Kind,FVector3d LocalDelta,double Yaw,double Pitch);
FSample Stellar(const WFTransit::FPlan& Plan,const WFTransit::FState& State);
FString Text(const FSample& Sample);
WFData::Map Audit();
}
