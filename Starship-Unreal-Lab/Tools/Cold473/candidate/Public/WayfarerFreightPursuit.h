#pragma once
#include "WayfarerData.h"
#include "WayfarerPursuit.h"
#include "WayfarerStellarTransit.h"

// MAIN403 candidate: a finite, port-relative encounter. Campaign admission is
// separate; reading an existing order never converts its interception rules.
namespace WFFreightPursuit {
inline constexpr double PatrolRadiusMetres=500.;
struct FState {
    bool DefenseReady=false; // Explicit command upgrades rules 1; loading never does.
    int32 BurstEnd=0;
    WFPursuit::FRun Run;
    FVector Anchor=FVector::ZeroVector; // double precision system metres
    FQuat Basis=FQuat::Identity;       // local X towards the protected approach
    FVector Patrol=FVector::ZeroVector;
    FRotator Heading=FRotator::ZeroRotator;
    double Elapsed=0, Remainder=0, Load=0;
    bool Auto=true, Blocked=false;
};
WAYFARERRUNTIME_API bool RequestDefense(FState& State,bool Enabled);
WAYFARERRUNTIME_API FString DefenseStatus(const FState& State);
bool Eligible(const FString& Order,const FString& Origin,const FString& Destination);
// Returns a real point on the existing approach, not a drill-world coordinate.
bool Contact(const WFTransit::FPlan& Plan,WFTransit::FState& State);
bool Begin(const WFTransit::FPlan& Plan,const WFTransit::FState& Contact,
           double Load,double PortOutput,double StarboardOutput,FState& Out);
bool Advance(FState& State,double Delta,FVector3f Manual={},double Vertical=0,
             bool AtHelm=true,bool Hold=false,double SpeedScale=1.);
bool Valid(const FState& State);
WFData::Map Record(const FState& State);
bool Restore(const WFData::Map& Data,FState& Out);
bool Project(const WFTransit::FPlan& Plan,WFTransit::FState& Transit,const FState& State);
bool ValidEncounter(const WFData::Map& Campaign);
FVector Position(const FState& State);
FVector RaiderPosition(const FState& State);
FQuat Rotation(const FState& State);
// This describes player observation, never the enemy's Tracking flag.
WFData::Map Presentation(const FState& State,bool Hold=false);
}
