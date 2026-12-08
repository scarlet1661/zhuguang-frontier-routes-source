#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/StreamableManager.h"
#include "WayfarerData.h"
#include "WayfarerNearStations.generated.h"

class UStaticMeshComponent;
class UWidgetComponent;

// Explicit candidate admission. No save fields and no normal-game activation.
// Assets and native contact meshes are loaded as one group on the game thread.
UCLASS()
class WAYFARERRUNTIME_API UWayfarerNearStations : public UActorComponent
{
    GENERATED_BODY()
public:
    bool Configure(USceneComponent* Frame,const WFData::Map& Manifest);
    void Update(const FString& Id,bool Enabled,FVector NavigationPositionCm);
    void Context(const FString& Id,bool Enabled);
    bool AdmitSweep(const FString& Id,FVector FromCm,FVector ToCm);
    void Reset();
    WFData::Map Audit() const;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    struct FGroup {
        FString Id,Failure;
        WFData::List Rows;
        TSharedPtr<FStreamableHandle> Handle;
        TArray<TWeakObjectPtr<UStaticMeshComponent>> Pieces;
        TWeakObjectPtr<UWidgetComponent> Sign;
        double LastRequested=0,Distance=MAX_dbl;
        bool Ready=false,Near=false;
    };
    TMap<FString,FGroup> Groups;
    UPROPERTY() TObjectPtr<USceneComponent> ParentFrame;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> OwnedPieces;
    UPROPERTY() TArray<TObjectPtr<UWidgetComponent>> OwnedSigns;
    FStreamableManager Stream;
    FString ActiveId;
    bool ActiveEnabled=false;
    void Request(FGroup& Group);
    void Complete(FGroup& Group);
    void Show(FGroup& Group);
    void Release(FGroup& Group);
};
