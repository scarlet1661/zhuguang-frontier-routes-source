#pragma once
#include "CoreMinimal.h"
#include "WayfarerStellar.h"
#include "WayfarerData.h"

// Pure CPU prototype. No actors, writes, random draws, economy or auto-docking.
// The future session adapter must atomically commit a proposed state BEFORE
// switching local scenes. These JSON records are QA data, not campaign saves.
namespace WFQuantum
{
struct FState {double Elapsed=0;bool Running=true;};
struct FStep {bool Valid=false,JustCompleted=false;double Consumed=0;FState State;};
WAYFARERRUNTIME_API bool Valid(const WFStellar::FRoute& R,const FState& S);
WAYFARERRUNTIME_API FStep Advance(const WFStellar::FRoute& R,const FState& S,double Delta);
WAYFARERRUNTIME_API FString Phase(const WFStellar::FRoute& R,const FState& S);
WAYFARERRUNTIME_API FVector3d Position(const WFStellar::FRoute& R,const FState& S);
WAYFARERRUNTIME_API WFData::Map Record(const WFStellar::FRoute& R,const FState& S);
WAYFARERRUNTIME_API bool Restore(const WFData::Map& Data,WFStellar::FRoute& R,FState& S);
}
