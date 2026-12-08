#pragma once
#include "WayfarerData.h"

// Versioned definitions are independent of actors, meshes and display names.
// C03 is an engineering prototype, not a purchasable/playable ship yet.
namespace WFVessel
{
struct FBay { int32 Units; bool Upper; };
struct FDefinition
{
    FString Id;
    int32 Version;
    bool Playable;
    TArray<FBay> Bays;
    TArray<int32> LoadOrder;
    int32 PhysicalUnits() const;
    bool Valid() const;
};
WAYFARERRUNTIME_API const FDefinition* Find(const FString& Id,int32 Version,bool RequirePlayable=true);
WAYFARERRUNTIME_API const FDefinition& Kestrel();
// Compatibility projection only. No random identity, ledger entry or save write.
// A future fleet payload must not silently fall back to the legacy ship.
WAYFARERRUNTIME_API WFData::Map Current(const WFData::Map& Data);
}
