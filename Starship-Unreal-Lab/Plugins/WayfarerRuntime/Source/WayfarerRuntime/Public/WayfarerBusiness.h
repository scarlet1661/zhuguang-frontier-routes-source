#pragma once
#include "WayfarerData.h"
namespace WFBusiness
{
// Derived from committed ledger entries only. Never persisted or used to pay money.
WAYFARERRUNTIME_API WFData::Map Summary(const WFData::Map& State);
// First identifiable industrial run, through the sale of the collected parts.
// Ambiguous mixed batches use the ordinary ledger instead.
WAYFARERRUNTIME_API WFData::Map FirstIndustrialRun(const WFData::Map& State);
}
