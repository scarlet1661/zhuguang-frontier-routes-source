#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Dom/JsonObject.h"
#include "WayfarerData.h"
#include "CollisionQueryParams.h"
#include "WayfarerFlightSpace.h"
#include "WayfarerWorld.generated.h"

class UFont;
class UWidgetComponent;
class UPrimitiveComponent;
class UBoxComponent;
class UStaticMeshComponent;
class UWayfarerNearStations;
class AWayfarerPlanetTerrain;
struct FWayfarerFlightSnapshot;

// Ship remains near the origin. Stations move in its inverse reference frame,
// matching the existing Unity flight model and keeping cabin physics stable.
UCLASS()
class WAYFARERRUNTIME_API AWayfarerWorld : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerWorld();
    UPROPERTY(EditAnywhere,Category="Migration") FString BindingData;
    bool InitializeBindings();
    bool ConfigureSurfaceHull();
    FBox NavigationHull() const {return SurfaceHull;}
    void SetVesselNavigationHull(const FBox& Bounds,const AActor* Ignore);
    double VesselFloor(const FString& PortId) const;
    bool SurfaceClearance(const FWayfarerFlightSnapshot& From,const FWayfarerFlightSnapshot& To,const FQuat* FromRotation=nullptr,const FQuat* ToRotation=nullptr) const;
    bool SurfaceServicePoint(const FString& Id,FVector& Point,FVector& Normal) const;
    WFData::Map AuditSurfacePort(const FString& Id=TEXT("agri_surface")) const;
    WFData::Map AuditOuterPort(const FString& Id) const;
    WFData::Map AuditSurfaceArt(const FString& Id) const;
    WFData::Map AuditSurfaceResources() const;
    void UpdateSurfaceSigns(const WFData::Map& State);
    WFData::Map AuditHangarSigns() const;
    void SetFlightPose(FVector PositionCm,FQuat Attitude);
    void UpdateFlightSpace(const FWayfarerGameplay& Game);
    bool EnablePlanetSurfaceCandidate();
    bool EnableOuterArtCandidate(const WFData::Map& Manifest);
    bool ConfigureOuterRegionArt();
    bool ConfigureRelayRestoration();
    void UpdateRelayRestoration(const WFData::Map& State);
    WFData::Map AuditRelayRestoration() const;
    bool ConfigureStationInterior();
    bool ConfigureNorthExterior561();
    bool ConfigureMineWorksite563();
    bool ConfigureMineRock568();
    bool HasMineCavern() const { return MineCavernMounted; }
    bool ConfigureMineEnvironment571();
    bool EnableMineEnvironment571(const WFData::Map& Layout);
    WFData::Map AuditMineEnvironment571() const;
    bool ConfigureRelaySurfaces565();
    bool EnableStationInteriorCandidate(const WFData::Map& Data);
    bool StationServicePoint(const FString& Id,FVector& Point,FVector& Normal) const;
    bool StationServiceReach(const FString& Id,const FVector& Eye) const;
    WFData::Map AuditStationInterior(const FString& Site=TEXT("outer_hub")) const;
    WFData::Map AuditOuterArt() const;
    AWayfarerPlanetTerrain* PlanetSurfaceCandidate() const {return PlanetTerrain.Get();}
    const WFFlightSpace::FSnapshot& FlightSpace() const {return SpacePresentation;}
    bool EnableNearStationsCandidate(const WFData::Map& Manifest);
    UWayfarerNearStations* NearStationsCandidate() const {return NearStations.Get();}
    bool ConfigureStellarContexts();
    bool SetStellarContext(const FString& Id,bool Enabled);
    void UpdateMineBeaconDetail();
    WFData::Map AuditStellarContext() const;
    void Advance(float Delta,const FString& Dock,const FVector* PersonFeet,bool CargoBusy);
    USceneComponent* Resolve(const FString& Source) const;
    virtual void Tick(float DeltaSeconds) override;
    static FVector Port(const FString& Id);
    FString DockedPort=TEXT("haven");
    bool Loading=false;
protected:
    virtual void BeginPlay() override;
private:
    UPROPERTY() TObjectPtr<UStaticMeshComponent> HavenServiceLamp;
    bool InitializeHavenServiceLamp();
    UPROPERTY() TObjectPtr<USceneComponent> WorldFrame;
    UPROPERTY() TObjectPtr<USceneComponent> SkyFrame;
    UPROPERTY() TMap<FString,TObjectPtr<USceneComponent>> Nodes;
    TMap<FString,USceneComponent*> BySource;
    TMap<FString,FVector> Rest;
    TMap<FString,float> Apertures;
    TArray<TSharedPtr<FJsonValue>> Hangars;
    FVector FlightPosition=FVector::ZeroVector;
    bool Ready=false;
    bool InitializeHangarSigns(const TMap<FString,AActor*>& Actors);
    bool InitializeSurfacePort();
    bool InitializeOuterPorts();
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> OuterContacts;
    bool InitializeSurfaceArt();
    void SetSurfaceSignText(int Index,const FString& Text);
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> SurfaceVisuals;
    UPROPERTY() TArray<TObjectPtr<UWidgetComponent>> SurfaceSigns;
    TArray<FString> SurfaceSignText;
    uint64 SurfaceSignState=MAX_uint64;
    bool InitializeGreenhouseSigns();
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GreenhouseSigns;
    FString GreenhousePhase=TEXT("<uninitialized>");
    UPROPERTY() TMap<FString,TObjectPtr<USceneComponent>> SurfaceRoots;
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> SurfaceContacts;
    FBox SurfaceHull=FBox(ForceInit);
    bool SurfaceHullReady=false;
    FCollisionQueryParams SurfaceQuery;
    UPROPERTY() TObjectPtr<UFont> HangarFont;
    UPROPERTY() TArray<TObjectPtr<UWidgetComponent>> HangarSigns;
    TArray<TWeakObjectPtr<UPrimitiveComponent>> LegacyHangarSigns;
    struct FContextComponent {
        TWeakObjectPtr<USceneComponent> Component;
        FString Port;
        bool Visible=false,Hidden=false;
        ECollisionEnabled::Type Collision=ECollisionEnabled::NoCollision;
    };
    TArray<FContextComponent> StellarComponents;
    FContextComponent LegacyPlanet;
    FString ActiveContext;
    bool ContextsEnabled=false,QuantumExteriorHidden=false;
    WFFlightSpace::FSnapshot SpacePresentation;
    UPROPERTY() TObjectPtr<UWayfarerNearStations> NearStations;
    UPROPERTY() TObjectPtr<AWayfarerPlanetTerrain> PlanetTerrain;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> OuterArt;
    // Runtime-only. The actor owns the display components and the near mesh must stay resident at far LOD.
    TMap<UStaticMeshComponent*,TStrongObjectPtr<UStaticMesh>> MineBeaconDetails;
    UPROPERTY() TMap<FString,TObjectPtr<UStaticMesh>> OuterArtVisualMeshes;
    bool OuterArtFromRelease=false;
    bool NorthExterior561Ready=false;
    bool MineWorksite563Ready=false;
    bool MineRock568Ready=false;
    bool MineCavernMounted=false;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> MineEnvironment571;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> MineEnvironmentContacts571;
    bool RelaySurfaces565Ready=false;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> RelayDamagedSkin;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> RelayDamagedArray;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> RelayRestoredArray;
    bool RelayOnline=false;
    UPROPERTY() TObjectPtr<USceneComponent> StationInteriorRoot;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> StationInteriorParts;
    UPROPERTY() TObjectPtr<USceneComponent> IndustrialInteriorRoot;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> IndustrialInteriorParts;
};
