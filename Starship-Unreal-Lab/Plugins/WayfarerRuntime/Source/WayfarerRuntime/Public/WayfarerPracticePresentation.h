#pragma once
#include "WayfarerPursuit.h"

// Read-only bindings for compact exercise panes. No commands,
// clocks or campaign data are owned here; Execute remains the final authority.
namespace WFPracticePresentation
{
enum class EPane : uint8 { Unsupported, Light, Shield, Limp };
enum class EPhase : uint8 { Running, Paused, Result };

struct FPropulsion
{
    // Fractions, not percentages. Capacity and balanced output are distinct.
    double PortCapacity=1., StarboardCapacity=1.;
    double PortOutput=1., StarboardOutput=1.;
    bool Balanced=false;
    WFPursuit::EResult FirstShot=WFPursuit::EResult::Pursuing;
};
struct FShield
{
    double Charge=1.;
    WFPursuit::EPlate Plate=WFPursuit::EPlate::None;
    double PlateIntegrity=1., Through=0.;
};
struct FAction
{
    FString Command;
    bool Enabled=false;
    bool Selected=false;
};
struct FGun
{
    bool Authorized=false, Arc=false, OnAim=false;
    int Ammo=0;
};
struct FSnapshot
{
    EPane Pane=EPane::Unsupported;
    EPhase Phase=EPhase::Running;
    WFPursuit::EResult Result=WFPursuit::EResult::Pursuing;
    FString Profile, RestartCommand;
    double SpeedMps=0.;
    double SeparationM=0., OpeningRateMps=0.;
    bool Auto=false, IncomingFired=false, Broadside=false;
    bool IncomingEnabled=false;
    double IncomingHeld=0., StrafeRemaining=0.;
    TOptional<double> ZoneDistanceM;
    TOptional<FGun> Gun;
    TOptional<FPropulsion> Propulsion;
    TOptional<FShield> Shield;
    TArray<FAction,TInlineAllocator<3>> Actions;

    bool Supported() const { return Pane!=EPane::Unsupported; }
    bool Active() const { return Supported()&&Phase==EPhase::Running; }
    // Only the four in-flight pane actions; navigation/exits keep their own rules.
    bool ActionEnabled(const FString& Command) const;
};

FSnapshot Read(const WFPursuit::FPractice& Practice);
}
