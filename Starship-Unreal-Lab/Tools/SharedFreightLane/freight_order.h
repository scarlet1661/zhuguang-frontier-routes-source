#pragma once
#include "WayfarerData.h"

namespace WFLane {
bool SharedFreightEnabled();
// Set only on the game thread while applying a matching successful server response.
extern WFData::Map ConfirmedOrder;
}
