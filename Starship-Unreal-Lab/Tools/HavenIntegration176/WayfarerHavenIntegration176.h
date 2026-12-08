#pragma once
#include "CoreMinimal.h"
class AWayfarerWorld;
class AWayfarerGameRuntime;
namespace WFHaven176 {
bool Install(AWayfarerWorld& World);
void Observe(AWayfarerGameRuntime& Runtime);
bool Finish(AWayfarerGameRuntime& Runtime);
}
