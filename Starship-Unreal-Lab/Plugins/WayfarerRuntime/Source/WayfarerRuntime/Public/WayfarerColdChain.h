#pragma once
#include "WayfarerData.h"
namespace WFCold
{
using namespace WFData;
WAYFARERRUNTIME_API Map Initial(bool Legacy=false);
WAYFARERRUNTIME_API FString Plan(int32 Roll,const FString& Previous,int32 Grade);
WAYFARERRUNTIME_API bool HasContract(const Map& D);
WAYFARERRUNTIME_API bool HasCargo(const Map& D);
WAYFARERRUNTIME_API bool Broken(const Map& D);
// Preserve equipment state, never previous cargo quality or voyage navigation.
WAYFARERRUNTIME_API void CarryFault(const Map& From,const Map& To);
WAYFARERRUNTIME_API bool Active(const Map& D);
WAYFARERRUNTIME_API bool Standby(const Map& D);
WAYFARERRUNTIME_API double DriveSpeedScale(const Map& D);
WAYFARERRUNTIME_API bool Valid(const Map& D);
WAYFARERRUNTIME_API TArray<FString> Advance(const Map& D,double Delta);
WAYFARERRUNTIME_API bool Allowed(const Map& D,const FString& Action);
WAYFARERRUNTIME_API FString Act(const Map& D,const FString& Action);
WAYFARERRUNTIME_API FString Status(const Map& D);
WAYFARERRUNTIME_API int32 FaultChance(const FString& Previous,int32 Grade);
WAYFARERRUNTIME_API double WarmRate(int32 Grade);
WAYFARERRUNTIME_API Map RiskSnapshot(const FString& Previous,int32 Grade);
WAYFARERRUNTIME_API Map Forecast(const Map& D,bool NextVoyage);
WAYFARERRUNTIME_API bool Bypassed(const Map& D);
WAYFARERRUNTIME_API bool Unsupported(const Map& D);
}
