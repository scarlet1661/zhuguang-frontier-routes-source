#pragma once
#include "WayfarerData.h"

// Optional purchased inventory. Legacy voyage liabilities are never rewritten.
namespace WFPumpStock
{
using namespace WFData;
constexpr int32 Price=120, Capacity=1;
WAYFARERRUNTIME_API bool Owned(const Map& D);
WAYFARERRUNTIME_API bool Active(const Map& D);
WAYFARERRUNTIME_API void BeginVoyage(const Map& D);
WAYFARERRUNTIME_API bool Apply(const Map& Economy,const Map& Entry);
WAYFARERRUNTIME_API bool CanIssue(const Map& D);
WAYFARERRUNTIME_API bool Issue(const Map& D);
WAYFARERRUNTIME_API bool Install(const Map& D);
WAYFARERRUNTIME_API bool Valid(const Map& D);
}
