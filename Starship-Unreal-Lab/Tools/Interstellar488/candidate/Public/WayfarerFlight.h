#pragma once
#include "CoreMinimal.h"
#include "WayfarerSurfaceNavigation.h"
#include "WayfarerData.h"
namespace WFGuide {struct FSample;}

struct FWayfarerFlightSnapshot
{
    FString Dock=TEXT("haven");
    // Preserve source Godot metres; convert only at the presentation boundary.
    FVector3f Position=FVector3f::ZeroVector;
    float Yaw=0,Pitch=0;
    FString SceneContext;
    WFData::Map StellarTransfer;
    WFData::Map InterstellarTransfer;
};

// Engine-independent navigation state. The session supplies transactional
// persistence and voyage hazards; absence of a writer always fails closed.
class WAYFARERRUNTIME_API FWayfarerFlight
{
public:
    FWayfarerFlightSnapshot State;
    FString Destination=TEXT("relay"),OriginPort=TEXT("haven"),Leg=TEXT("transit"),Notice;
    FString DeliveryPort; // Signed consignment destination. Empty for free travel.
    float Speed=0;
    float MainDriveOrder=0; // Transient positive acceleration along the bow, never saved.
    float PropulsionLimit=180.f; // Rule-derived; not a second persisted state.
    bool Cruise=false,Docking=false,SaveFailed=false,ReadOnly=false,CanTravel=false,FreeFlight=true;
    TFunction<bool(const FWayfarerFlightSnapshot&,bool)> Persist;
    TFunction<void(float)> AdvanceVoyage;
    // Explicit opt-in only; current three stations do not configure a surface
    // profile. Refuse missing/invalid clearance rather than silently using it.
    bool ConfigureSurfacePort(const FWayfarerSurfaceProfile& Profile,TFunction<bool(FVector3f,FVector3f)> SweptClearance,
        TFunction<bool(const FWayfarerFlightSnapshot&,const FWayfarerFlightSnapshot&)> HullClearance={});
    bool ConfigureSurfacePorts(const TArray<FWayfarerSurfaceProfile>& Profiles,TFunction<bool(FVector3f,FVector3f)> SweptClearance,
        TFunction<bool(const FWayfarerFlightSnapshot&,const FWayfarerFlightSnapshot&)> HullClearance={});
    FString SurfacePhase;
    FString StopReason; // UI telemetry only; no save field.
    bool StartJourney(bool Aboard,bool CargoBusy);
    bool Checkpoint();
    void Stop();
    void SuspendManual(){ManualThrottle=0;}
    void Tick(float Delta,bool BoardingStowed,FVector3f Manual=FVector3f::ZeroVector,bool AtHelm=false,float Vertical=0);
    FVector3f Forward() const;
    float Distance() const;
    FString Status() const;
    bool ManualThrustActive() const{return ManualThrottle>.5f;}
    WFGuide::FSample Guidance() const;
    static FVector3f Port(const FString& Id);
    static constexpr float StationLineBand=6.f;
    static constexpr float OuterBerthMetres=90.f;
    static bool Safe(FVector3f Position);
    bool LocalSafe(FVector3f Position) const;
    FVector PresentationPosition() const {return FVector(-State.Position.Z,State.Position.X,State.Position.Y)*100.;}
    FQuat PresentationRotation() const {return FRotator(FMath::RadiansToDegrees(State.Pitch),-FMath::RadiansToDegrees(State.Yaw),0).Quaternion();}
private:
    FString ArrivalNotice(bool Surface) const;
    float Clock=0,ManualThrottle=0;
    // A berth can be approached astern or sideways. Carry its actual velocity
    // into the first manual/braking ticks, independently of the ship's nose.
    FVector3f DockMotionDirection=FVector3f::ZeroVector;
    FVector3f AdvanceLocalDrive(float Throttle,float Delta);
    FVector3f Approach() const;
    TMap<FString,FWayfarerSurfaceProfile> Surfaces;
    TFunction<bool(FVector3f,FVector3f)> SurfaceClearance;
    TFunction<bool(const FWayfarerFlightSnapshot&,const FWayfarerFlightSnapshot&)> SurfaceHullClearance;
    bool SurfaceConfigurationFailed=false;
    bool IsSurface(const FString& Id) const;
    bool TickSurface(float Delta,bool BoardingStowed);
};
