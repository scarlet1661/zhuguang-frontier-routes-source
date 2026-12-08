#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerFlightSpace.h"
#include "WayfarerFlightVisuals.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class USkyAtmosphereComponent;
class UDirectionalLightComponent;
class AWayfarerGameRuntime;
class AWayfarerWorldReference;
namespace WFFlightVisuals
{
enum class EPatrolCue : uint8 { None, Approaching, Reached, Missed };
// The exercise clock is frozen by pause and by its result; arrival must be explicit.
WAYFARERRUNTIME_API double PatrolGain(EPatrolCue Cue,double Clock);
// Returns INDEX_NONE beyond the existing 6 km visibility limit.
WAYFARERRUNTIME_API int32 SelectBuoyLOD(double DistanceMetres,int32 Previous);
// Transient rendering state only. Neither flight integration nor persistence.
struct FState
{
    WFTransitPresentation::FCursor Cursor;
    FGuid Epoch; FString View;
    double Clock=0,FlowClock=0,FlowRate=0,ShotAge=0,ShotDuration=0;
    float Ring=0,Motes=0,Sheath=0,Streaks=0,ShotGain=0;
    WFTransitPresentation::ECue Shot=WFTransitPresentation::ECue::None;
    void Advance(const WFFlightSpace::FSnapshot& S,double Delta,bool Enabled);
};
WAYFARERRUNTIME_API WFData::Map Audit(AWayfarerGameRuntime& Runtime);
}

UCLASS()
class WAYFARERRUNTIME_API AWayfarerFlightVisuals : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerFlightVisuals();
    bool Initialize();
    void Update(AWayfarerGameRuntime& Runtime,float Delta);
    void DrivePlumes(FVector Eye,double Clock,double Order,double Port,double Starboard,bool Balanced,USceneComponent* VesselRoot=nullptr);
    void PracticeField(const WFFlightSpace::FSnapshot& Scene,FQuat Attitude,FVector Eye,FQuat View,FIntPoint Viewport,double Clock,WFFlightVisuals::EPatrolCue Patrol=WFFlightVisuals::EPatrolCue::None);
    void PlaceBuoys(const WFFlightSpace::FSnapshot& Scene,FQuat ShipInverse,FVector Eye,float Fov,int32 Width,double Clock,WFFlightVisuals::EPatrolCue Patrol=WFFlightVisuals::EPatrolCue::None);
    void RefreshHUDMasks(AWayfarerGameRuntime& Runtime);
    // Paired acceptance capture; does not change the state clock or game data.
    void SetComparisonHidden(bool Hidden,bool WholeScene=false);
    WFData::Map Inspect() const;
    WFFlightVisuals::FState State;
    bool Ready=false,ComparisonHidden=false;
protected:
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    void InitializeDrivePlumes(USceneComponent* VesselRoot=nullptr);
    void ClearDrivePlumes();
    TWeakObjectPtr<USceneComponent> DriveRoot;
    bool SnowowlPlumes=false;
    void AlignSun(const WFFlightSpace::FSnapshot& Scene,FQuat Attitude,bool MineCavern=false);
    void RestoreCavernFill();
    TWeakObjectPtr<UDirectionalLightComponent> CavernFill;
    FQuat PriorFillRotation=FQuat::Identity;
    bool CavernFillAligned=false;
    FQuat PriorSunRotation=FQuat::Identity;
    TEnumAsByte<EComponentMobility::Type> PriorSunMobility=EComponentMobility::Static;
    bool SunDriven=false;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> PlumeMeshes;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> PlumeMaterials;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> CoreMaterials;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Cores;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> CoreOriginals;
    FVector Nozzles[2]={};
    FLinearColor CoreEmission[2],CoreTint[2];
    double Output[2]={-1.,-1.},CoreGain[2]={-1.,-1.};
    int32 PlumeFrame[2]={INDEX_NONE,INDEX_NONE};
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Fx;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> FxMaterials;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Buoys;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Lane;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> LaneMaterials;
    UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Atmosphere;
    UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
    UPROPERTY() TObjectPtr<AWayfarerWorldReference> WorldReference;
    bool WorldReferenceAttempted=false;
    bool PriorSun=false,AtmosphereActive=false; int PriorSunIndex=0;
    int Quality=2; double MarkerClock=0,DriveClock=0;
    FString Context;
    static constexpr int32 BuoySlots=7;
    FString BuoyIdentity[BuoySlots];
    int32 BuoyLOD[BuoySlots]={INDEX_NONE,INDEX_NONE,INDEX_NONE,INDEX_NONE,INDEX_NONE,INDEX_NONE,INDEX_NONE};
    FLinearColor HudMasks[8];
    TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> HudMaskTargets;
    struct FBuoyTintCache
    {
        TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> Materials;
        FLinearColor Tint=FLinearColor::Transparent;
    };
    FBuoyTintCache BuoyTints[BuoySlots*3];
};
