#pragma once
#include "CoreMinimal.h"

// Local inertial frame, metres and seconds. The encounter and camera do not share a clock.
namespace WFPursuit
{
constexpr double StepSeconds = .02;
struct FDrive { double Acceleration, SpeedLimit; };
FDrive Hauler(double LoadFraction, double DriveHealth);

struct FShip {
    FVector Position = FVector::ZeroVector, Velocity = FVector::ZeroVector;
};
enum class EResult : uint8 { Pursuing, LostContact, Patrol, Intercepted, HullHit, ClearPass, ShotBlocked, ShieldStop, MissedGate };
struct FPursuitArena {
    TOptional<FBox> Cover;       // Solid greybox, used for both sensors and hull sweeps.
    TOptional<FVector> Patrol;   // Centre of an actively defended approach, metres.
    double PatrolRadius = 250;
    double StandOffMetres = 0; // zero preserves drill interception; freight shadowing avoids a deliberate ram
    bool EndOnMissedGate = true;
};
struct FRound { FVector Position, Velocity; double Remaining; };
struct FDefense {
    bool Authorized=false, Arc=false, OnAim=false;
    int32 Ammo=18, Fired=0, Hits=0, Breaks=0;
    double Yaw=0, Pitch=0, Cooldown=0, Heat=0, BreakRemaining=0;
    FVector BreakVelocity=FVector::ZeroVector;
    TArray<FRound> Rounds;
};
enum class EPlate : uint8 { None, Bow, Stern, Port, Starboard, Dorsal, Ventral, PortDrive, StarboardDrive };
struct FProtection {
    bool Equipped=false;
    double Charge=1., Absorbed=0., PlateIntegrity=1., Through=0.;
    EPlate Plate=EPlate::None;
    FVector ShieldContact=FVector::ZeroVector;
};
struct FIncoming {
    bool Enabled=false, Fired=false;
    FRotator Aim=FRotator::ZeroRotator;
    double Held=0, Deployment=0, Closest=TNumericLimits<double>::Max();
    FRound Round{FVector::ZeroVector,FVector::ZeroVector,0};
    FVector Launch=FVector::ZeroVector, ContactLocal=FVector::ZeroVector;
};
// Available main-engine output, independently of helm orders. Balancing throttles the good side.
struct FTwinDrive {
    double Port=1., Starboard=1.;
    bool Balanced=false;
    EResult FirstShot=EResult::Pursuing;
    double ImpactAge=0.;
    double Available() const {return Balanced?FMath::Min(Port,Starboard):(Port+Starboard)*.5;}
};
struct FRun {
    TOptional<FTwinDrive> TwinDrive;
    FProtection Protection;
    FIncoming Incoming;
    FDefense Gun;
    FShip Hauler, Raider;
    FVector LastSeen = FVector::ZeroVector, ObservedVelocity = FVector::ZeroVector;
    bool Tracking = true;
    double Unseen = 0, SearchTravel = 0, InFiringSolution = 0;
    EResult Result = EResult::Pursuing;
};
// One incoming segment in K-01 body space (metres), for an unshielded freight hull.
// A pierced fairing may leave a breach without reducing the engine output.
struct FDriveContact { EPlate Plate=EPlate::None; double Through=0., LostOutput=0.; };
bool SweepFreightHull(FVector From,FVector To,FDriveContact& Contact);
FRun Start(FShip Hauler, FShip Raider);
double Separation(const FRun& Run);
double OpeningRate(const FRun& Run);
// Thrust is a world-space command (magnitude 0..1). Navigation and manual flight use the same integrator.
void Step(FRun& Run, FDrive Drive, FVector Thrust, const FPursuitArena& Field, FRotator Heading=FRotator::ZeroRotator);

// Isolated flight exercise. These are resettable hull profiles, not campaign cargo or damage.
enum class EPatchStage : uint8 { Standby, EnRoute, Permission, Isolating, Isolated, Bypassing, Limited };
struct FFieldPatch {
    EPatchStage Stage=EPatchStage::Standby;
    bool OperatorAtConsole=false, CrewPresent=false, CrewBlocked=false, ConsoleView=false, LockerView=false;
    int32 RepairKits=2;
    double WorkSeconds=0., DamagedOutput=1.;
};
struct FPractice {
    TOptional<FFieldPatch> Patch;
    bool PatchCommand(const FString& Order);
    void TickPatch();
    FRun Run;
    FPursuitArena Field;
    FDrive Drive;
    double MainDriveOrder=0.; // Forward command from the last integrated physics step.
    FString Profile;
    double Elapsed = 0, Remainder = 0, ResultAge=0, StrafeRemaining=0;
    FVector StrafeDirection=FVector::ZeroVector;
    void Evade();
    bool Broadside=false;
    FRotator Heading = FRotator::ZeroRotator;
    bool Auto = true, Paused = false;
    explicit FPractice(const FString& Name);
    void Advance(double Delta, FVector3f Manual, double Vertical);
};
}
