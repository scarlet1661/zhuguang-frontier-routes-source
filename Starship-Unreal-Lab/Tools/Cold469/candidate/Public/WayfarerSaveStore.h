#pragma once
#include "WayfarerData.h"

// Unreal owns a separate campaign. Tests may only use a unique Verification
// fixture directory; there is no Unity/Godot discovery or import operation.
class WAYFARERRUNTIME_API FWayfarerSaveStore
{
public:
    static constexpr int32 LatestEnvelopeVersion=30;
    FWayfarerSaveStore();
    static TUniquePtr<FWayfarerSaveStore> Fixture(const FString& UniqueDirectory);
    WFData::Map Load();
    bool Persist(const WFData::Map& State);
    bool ReadOnly=false;
    FString Warning;
    // Read-only presentation metadata; never encoded into campaign data.
    FString StatusCode,LoadKind;
    int32 LastError=0;
    const FString& Path() const {return FilePath;}
    static FString Encode(const WFData::Map& State);
    static WFData::Map Decode(const FString& Text);
private:
    explicit FWayfarerSaveStore(FString File);
    FString FilePath,Token;
    bool Loaded=false;
    FString FileToken() const;
    bool Attempt(const WFData::Map& State);
};
