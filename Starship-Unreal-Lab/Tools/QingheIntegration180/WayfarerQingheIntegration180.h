#pragma once
#include "CoreMinimal.h"
class AWayfarerWorld;
class AWayfarerGameRuntime;
namespace WFQinghe180 {
bool ConvexPreflight();
bool Install(AWayfarerWorld& World);
void Observe(AWayfarerGameRuntime& Runtime);
bool Finish(AWayfarerGameRuntime& Runtime);
}
