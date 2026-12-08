#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerCargo.h"
#include "WayfarerCargoPresentation.generated.h"
class UStaticMesh;
class UMaterialInstanceDynamic;
class AWayfarerMechanisms;
namespace WFVesselInterior {class FScene;}

// Only reuses the existing imported cargo assets; no procedural replacement art.
UCLASS()
class WAYFARERRUNTIME_API AWayfarerCargoPresentation : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerCargoPresentation();
    UPROPERTY(EditAnywhere,Category="Migration") FString BindingData;
    FWayfarerCargo Model;
    bool InitializeBindings(AWayfarerMechanisms* Mechanisms=nullptr);
    // Reuse the cargo library, but never drive K01 mechanisms for another vessel.
    bool ConfigureVessel(const WFVessel::FDefinition& Definition,int Capacity,const TArray<FWayfarerCargoTrack>& Routes,const WFData::Map& Value);
    // The coordinator prevalidates the replacement model before committing a switch.
    void AdoptVessel(FWayfarerCargo&& Replacement,const WFData::Map& Value,AWayfarerMechanisms* Legacy,WFVesselInterior::FScene* Scene);
    FWayfarerCargo KestrelModel(const WFData::Map& Value) const;
    void Sync(const WFData::Map& State);
    void Enqueue(const WFData::Map& Before,const WFData::Map& After);
    void Advance(float Delta,bool BoardingReady,const FVector3f* Crew=nullptr);
    void Apply();
    void SetSessionState(const WFData::Map& Value){State=Value;}
    void ClearWarehouse();
    USceneComponent* ResolveRover(const FString& Source) const;
    int32 CollisionCount() const;
    // Scene is owned by the vessel coordinator and must outlive this actor.
    void BindVesselInterior(WFVesselInterior::FScene& Scene){Interior=&Scene;}
    FString RigError;
    double WheelGapCm=0;
    double SurfaceWheelTravel=0;
    FTransform RoverPoseInShip() const;
private:
    WFData::Map Data,State;
    UPROPERTY() TObjectPtr<AWayfarerMechanisms> Ship;
    UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Meshes;
    // One shared override for the six S1 secured straps, including cargo rebuilt after transfers.
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SecuredStrapMaterial;
    UPROPERTY() TObjectPtr<USceneComponent> Rover;
    UPROPERTY() TObjectPtr<USceneComponent> Carrier;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Bays;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Received;
    UPROPERTY() TMap<FString,TObjectPtr<USceneComponent>> RoverNodes;
    TMap<FString,UStaticMesh*> ByAsset;
    TArray<FString> BayKeys;
    FString CarrierKey;
    bool Ready=false;
    WFVesselInterior::FScene* Interior=nullptr;
    TArray<FVector> WheelCentres;
    TWeakObjectPtr<UPrimitiveComponent> LastWheelSupport;
    FVector LastSurfaceAt=FVector::ZeroVector,LastSupportAt=FVector::ZeroVector;
    double SurfaceHeading=0;
    bool SurfaceReady=false;
    bool FollowSurface(FVector& At,FQuat& Rotation);
    USceneComponent* Node(USceneComponent* Parent);
    USceneComponent* Visual(const FWayfarerBay& Bay,bool Secured);
    void AddMesh(const WFData::Map& Spec,USceneComponent* Parent,const FTransform& Local);
    void Erase(USceneComponent* Part);
    static void Active(USceneComponent* Part,bool Enabled);
    FString Key(const FWayfarerBay& Bay,bool Secured) const;
    void PoseRover();
};
