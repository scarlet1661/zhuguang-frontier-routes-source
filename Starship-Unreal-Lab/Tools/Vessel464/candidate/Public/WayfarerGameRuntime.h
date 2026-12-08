#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerGameplay.h"
#include "WayfarerSaveStore.h"
#include "WayfarerPursuit.h"
#include "WayfarerGameRuntime.generated.h"
class FWayfarerVesselBinding;
class AWayfarerMechanisms;
class AWayfarerWorld;
class AWayfarerCharacter;
class AWayfarerCargoPresentation;
class AWayfarerCabinPresentation;
class AWayfarerEngineerPawn;
class AWayfarerFlightVisuals;
UCLASS()
class WAYFARERRUNTIME_API AWayfarerGameRuntime : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerGameRuntime();
    virtual ~AWayfarerGameRuntime() override;
    UPROPERTY(EditAnywhere,Category="Migration") FString VesselBindingData;
    TSharedPtr<FWayfarerVesselBinding> VesselBinding;
    bool InitializeVesselPresentation();
    bool SwitchVesselPresentation(const WFData::Map& Quote);
    bool VesselStowed() const;
    bool VesselBoardingReady() const;
    float VesselBoardingExtension() const;
    UPROPERTY(EditAnywhere,Category="Migration") FString CargoBindingData;
    UPROPERTY(EditAnywhere,Category="Migration") FString CabinBindingData;
    FString FixtureDirectory;
    TUniquePtr<FWayfarerGameplay> Game;
    TUniquePtr<FWayfarerSaveStore> Save;
    UPROPERTY() TObjectPtr<AWayfarerMechanisms> Ship;
    UPROPERTY() TObjectPtr<AWayfarerWorld> Stations;
    UPROPERTY() TObjectPtr<AWayfarerCargoPresentation> Cargo;
    UPROPERTY() TObjectPtr<AWayfarerCabinPresentation> Cabin;
    UPROPERTY() TObjectPtr<AWayfarerCharacter> Player;
    UPROPERTY() TObjectPtr<AWayfarerEngineerPawn> Engineer;
    UPROPERTY() TObjectPtr<AWayfarerFlightVisuals> FlightVisuals;
    void UpdateFlightVisuals(float Delta);
    void UpdateEngineer(float Delta);
    AWayfarerEngineerPawn* SpawnEngineer();
    FString EngineerSpawnFailure;
    double EngineerSpawnRetry=0.;
    bool Initialize(TFunction<int32(int32,int32)> SyntheticRandom={});
    // Startup-only admission. Existing in-flight records retain their own rules.
    void ApplyFlightProfile();
    void AttachPlayer(AWayfarerCharacter* Character);
    void BindVesselPlayerRoot(USceneComponent* Root);
    TWeakObjectPtr<USceneComponent> VesselPlayerRoot;
    bool ConfigureSurfaceNavigation();
    bool LandingRequired() const;
    // Initialize fully validates the session before exposing the runtime.
    bool IsReady() const {return Game&&Game->Session.Data().IsValid();}
    FString InteractionTarget() const;
    bool InteractionPoint(const FString& Id,FVector& Point,FVector& Normal) const;
    void Interact();
    void TogglePause();
    void TogglePanel(const FString& Id);
    void Execute(const FString& Command);
    virtual void Tick(float DeltaSeconds) override;
    void Simulate(float Delta,FVector3f Manual=FVector3f::ZeroVector,float Vertical=0);
    void RefreshInput();
    TWeakObjectPtr<AActor> Interceptor;
    TWeakObjectPtr<class UWidgetComponent> ContactMarker;
    FString ContactRange;
    void UpdateInterceptor();
    void PresentInterceptor(FVector ShipRelativeCm,FQuat ShipRelativeRotation);
    UPROPERTY() TObjectPtr<AWayfarerEngineerPawn> DrillEngineer;
    TOptional<WFPursuit::FPractice> PursuitPractice;
    void StartPursuitPractice(const FString& Profile);
    void EndPursuitPractice();
    void PresentPracticeGun();
    void PresentKitLocker(float Delta,int32 Stock);
    void ClearKitLocker();
    TWeakObjectPtr<AActor> KitLocker;
    TWeakObjectPtr<UStaticMeshComponent> KitSlots[2];
    int32 LockerStock=0, WithdrawingSlot=INDEX_NONE;
    float WithdrawalTime=0;
    TWeakObjectPtr<AActor> PracticeGun;
    TWeakObjectPtr<UStaticMeshComponent> PracticeYaw, PracticeBarrels;
    TArray<TWeakObjectPtr<UStaticMeshComponent>> PracticeTracers;
    TWeakObjectPtr<UStaticMeshComponent> EnemyBarrels, EnemyDoorL, EnemyDoorR;
    TWeakObjectPtr<UStaticMeshComponent> FreightTracer;
    bool PracticeTracerHostile=false, PracticeShieldTint=false;
    void UpdatePursuitPractice(float Delta,FVector3f Manual,float Vertical);
    void EnsurePracticeGun();
    void PresentFreightGun405(const WFFreightPursuit::FState& State);
    FString StartupError;
    void OpenBugReport();
    bool SubmitBugReport(const FString& Description);
    void CloseBugReport();
    void CopyBugReport();
    void PollBugScreenshot();
    FString ReportDirectory,ReportId,ReportError;
    bool ReportCapturePending=false,ReportSaved=false;
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    TWeakObjectPtr<class ACameraActor> PracticeCamera;
    TWeakObjectPtr<AActor> PreviousView;
    float FixedClock=0;
    FDelegateHandle Deactivated;
    WFData::Map ReportData;
    double ReportCaptureDeadline=0;
    void LoseFocus();
};
