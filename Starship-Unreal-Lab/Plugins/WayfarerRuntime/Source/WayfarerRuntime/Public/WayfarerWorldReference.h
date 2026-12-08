#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerData.h"
#include "WayfarerFlightSpace.h"
#include "WayfarerWorldReference.generated.h"

class FWayfarerGameplay;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
namespace WFFlightSpace { struct FSnapshot; }
namespace WFWorldReference
{
struct FBody
{
    FString Id;
    FVector3d CenterMetres,Axes[3];
    double RadiusMetres=0;
};
struct FDisk
{
    bool Visible=true;
    FVector3d Direction,Axes[3],SunDirection;
    // Gap is evaluated in double precision, not 1 - a rounded float radius.
    double DistanceMetres=0,Gap=1,AngularRadius=0;
};
struct FPlan
{
    bool Valid=false,Frozen=false;
    FString Reason;
    TArray<FDisk> Bodies;
    FDisk Star;
    double BackgroundDepthCm=10000000.;
    FVector3d SystemAxes[3] = {FVector3d::XAxisVector, FVector3d::YAxisVector, FVector3d::ZAxisVector};
};
WAYFARERRUNTIME_API const TArray<FBody>& Definitions();
WAYFARERRUNTIME_API FVector3d StarCenter(const FString& System=TEXT("home"));
WAYFARERRUNTIME_API FPlan Read(const FWayfarerGameplay& Game,FVector3d EyeCm,bool PlanetSurface=false);
FPlan Read(const WFFlightSpace::FSnapshot& Space,FQuat Attitude,FVector3d EyeCm,bool PlanetSurface=false);
// Oracle for rendered ray ownership. Returns -1 for sky, 0..2 bodies, 3 star.
WAYFARERRUNTIME_API int Hit(const FPlan& Plan,FVector3d Ray,double* Metres=nullptr);
}

// Presentation-only masked background. It has no physical sphere, collision,
// navigation, clock or persistence. Local ship/port depth stays in front.
UCLASS()
class WAYFARERRUNTIME_API AWayfarerWorldReference : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerWorldReference();
    bool Initialize(USceneComponent* LegacyStarGroup=nullptr);
    void Apply(const WFWorldReference::FPlan& Plan,FVector EyeCm,FQuat View,float HorizontalFov,float Aspect);
    // Cache scene ownership; project it only after PlayerCameraManager updates.
    void UpdateScene(const WFFlightSpace::FSnapshot& Scene,FQuat Attitude,bool PlanetSurface=false,FString RenderedBody=FString(),double TerrainDepthCm=0);
    virtual void Tick(float DeltaSeconds) override;
    WFData::Map Inspect() const;
    UMaterialInstanceDynamic* Material() const {return Dynamic.Get();}
private:
    void SetStarFieldVisible(bool Visible);
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Screen;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Dynamic;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> StarField;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> StarMaterial;
    float DeepSpaceStarGain=0.f;
    TWeakObjectPtr<USceneComponent> LegacyStars;
    TArray<TWeakObjectPtr<UStaticMeshComponent>> ReplacedStars;
    bool StarFieldVisible=false;
    bool Ready=false;
    WFWorldReference::FPlan Last;
    WFFlightSpace::FSnapshot Scene;
    FQuat SceneAttitude=FQuat::Identity;
    FString TerrainBody;
    double TerrainDepth=0;
    bool HasScene=false,UsePlanetSurface=false;
};
