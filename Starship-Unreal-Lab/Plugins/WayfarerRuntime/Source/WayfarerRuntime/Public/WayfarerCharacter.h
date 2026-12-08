#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "WayfarerOrbit.h"
#include "WayfarerCharacter.generated.h"
class UCameraComponent;
class USpotLightComponent;
class AWayfarerGameRuntime;

UCLASS()
class WAYFARERRUNTIME_API AWayfarerCharacter : public ACharacter
{
    GENERATED_BODY()
public:
    AWayfarerCharacter();
    virtual void Tick(float DeltaSeconds) override;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    UFUNCTION(BlueprintCallable, Category="Wayfarer") void ToggleSeat();
    UFUNCTION(BlueprintCallable, Category="Wayfarer") void SetExternal(bool Value);
    void UpdateOrbit(float Delta=0,bool Reveal=false);
    // Explicit isolated admission until same-source Shipping/GPU acceptance.
    void EnableFlightCameraCandidate(bool Enabled);
    void ResetOrbit();
    // Physical ship frame; camera zoom is not stored in campaign data.
    void ConfigureVesselSeat(USceneComponent* Root);
    bool HasVesselSeat() const {return VesselSeatRoot.IsValid();}
    FVector VesselSeatAim() const;
    bool InVesselSeatRange() const;
    bool FlightCameraCandidate=false;
    bool OrbitStartPenetrating=false;
    const WFOrbit::FCamera& OrbitState() const {return FlightOrbit;}
    float OrbitDistance() const {return Distance;}
    // MouseY is positive upwards after FSceneViewport converts screen coordinates.
    void ApplyLookDelta(float X,float Y,bool OrbitOrSeatDrag);
    UPROPERTY(VisibleAnywhere, Category="Wayfarer") TObjectPtr<UCameraComponent> Camera;
    UPROPERTY(VisibleAnywhere, Category="Wayfarer") TObjectPtr<USpotLightComponent> Torch;
    bool Seated=false,External=true;
    UPROPERTY() TObjectPtr<AWayfarerGameRuntime> Runtime;
    void SetInterfaceBlocked(bool Value);
    void FocusScreen(const FVector* Point);
    bool ScreenFocused=false;
protected:
    virtual void BeginPlay() override;
private:
    bool Menu=false;
    FVector ScreenTarget=FVector::ZeroVector;
    TWeakObjectPtr<USceneComponent> VesselSeatRoot;
    FVector ReturnPosition;
    FRotator ReturnRotation;
    float OrbitYaw=-.68f,Elevation=.36f,Distance=4300;
    WFOrbit::FCamera FlightOrbit;
    double OrbitArm=4300;
    FRotator BerthLookOffset=FRotator::ZeroRotator;
    float BerthFovExtra=0;
    void ToggleTorch();
    void ToggleMenu();
    void WorkbenchKey(FKey Key);
    bool RouteWorkbenchKey(FKey Key);
    void ToggleView();
    void ZoomOrbit(float Value);
    void ApplyCursor();
    void Interact();
    void Travel();
    void StopFlight();
    void Journal();
    void DeckMap();
    void Details();
    void JumpIfAllowed();
    void BugReport();
    void ComparisonShot();
};
UCLASS()
class WAYFARERRUNTIME_API AWayfarerPhaseOneHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
};
UCLASS()
class WAYFARERRUNTIME_API AWayfarerGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AWayfarerGameMode();
};
