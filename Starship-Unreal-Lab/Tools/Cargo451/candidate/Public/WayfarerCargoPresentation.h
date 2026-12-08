#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerCargo.h"
#include "WayfarerCargoPresentation.generated.h"
class UStaticMesh;
class UMaterialInstanceDynamic;
class AWayfarerMechanisms;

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
    void Sync(const WFData::Map& State);
    void Enqueue(const WFData::Map& Before,const WFData::Map& After);
    void Advance(float Delta,bool BoardingReady,const FVector3f* Crew=nullptr);
    void Apply();
    void SetSessionState(const WFData::Map& Value){State=Value;}
    void ClearWarehouse();
    USceneComponent* ResolveRover(const FString& Source) const;
    int32 CollisionCount() const;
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
    USceneComponent* Node(USceneComponent* Parent);
    USceneComponent* Visual(const FWayfarerBay& Bay,bool Secured);
    void AddMesh(const WFData::Map& Spec,USceneComponent* Parent,const FTransform& Local);
    void Erase(USceneComponent* Part);
    static void Active(USceneComponent* Part,bool Enabled);
    FString Key(const FWayfarerBay& Bay,bool Secured) const;
    void PoseRover();
};
