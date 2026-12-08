#pragma once
#include "WayfarerData.h"

// Content identity is independent of actor names, art assets and save instances.
// These immutable definitions preserve the v1 campaign terms. New term revisions
// require an explicit snapshot/migration contract before changing accepted orders.
namespace WFCatalog
{
constexpr int32 LatestSaveSchema=26;
struct FPlace
{
    FString Id, Name;
    FVector3f Position; // Existing simulation coordinates in metres, Y up.
    bool LegacyMarket;
    bool Surface=false; // Surface port; market admission is queried separately.
    int32 SaveSchema=1; // Minimum reader version understanding this destination.
    bool HasRepairYard=false; // Port capability, independent of market admission.
};
struct FContract
{
    FString Id, Name;
    TArray<FString> Batches;
    int32 Gross;
    bool Cold;
    FString FixedDestination; // Empty means the player's selected route.
    int32 Revision=1, Service=70, LossPercent=50;
    bool Legacy=true;
    FString FixedOrigin;
    int32 SupplyBatch=0, CompletionBonus=0; // Immutable three-batch agreement terms; zero for ordinary jobs.
    int32 Units() const { return Batches.Num()*4; }
};
struct FClient { FString Id, Name, Contact, Port, SupplyContract, ReturnContract; };
WAYFARERRUNTIME_API const TArray<FClient>& Clients();
WAYFARERRUNTIME_API const FClient* FindClient(const FString& Id);
WAYFARERRUNTIME_API const TArray<FPlace>& Places();
WAYFARERRUNTIME_API const TArray<FContract>& Contracts(); // Player-facing order.
WAYFARERRUNTIME_API const FPlace* FindPlace(const FString& Id);
WAYFARERRUNTIME_API bool IsOuter(const FString& Id);
WAYFARERRUNTIME_API bool IsUnmanned(const FString& Id);
WAYFARERRUNTIME_API bool IsSurface(const FString& Id);
WAYFARERRUNTIME_API int32 PlaceSchema(const FString& Id);
WAYFARERRUNTIME_API int32 ContractSchema(const FString& Id);
WAYFARERRUNTIME_API const FContract* FindContract(const FString& Id);
WAYFARERRUNTIME_API bool Validate(FString& Error);
WAYFARERRUNTIME_API WFData::Map OrderData(const FString& Id); // Detached v1 JSON.
// History is append-only. Editing a released revision invalidates old campaigns.
WAYFARERRUNTIME_API const FContract* FindRevision(const FString& Id,int32 Revision);
WAYFARERRUNTIME_API const FContract* StateContract(const WFData::Map& State);
WAYFARERRUNTIME_API WFData::Map Snapshot(const FContract& Contract,const FString& Instance,const FString& Origin,const FString& Destination);
WAYFARERRUNTIME_API bool ValidSnapshot(const WFData::Map& Terms);
WAYFARERRUNTIME_API bool ValidStateTerms(const WFData::Map& State);
WAYFARERRUNTIME_API bool UnsupportedState(const WFData::Map& State);
}
