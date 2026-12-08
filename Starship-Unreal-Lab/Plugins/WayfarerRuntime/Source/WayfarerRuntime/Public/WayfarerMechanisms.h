#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Dom/JsonObject.h"
#include "WayfarerMechanisms.generated.h"

UCLASS()
class WAYFARERRUNTIME_API AWayfarerMechanisms : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerMechanisms();
    UPROPERTY(EditAnywhere, Category="Migration") FString BindingData;
    UFUNCTION(BlueprintCallable, Category="Wayfarer") void SetDocked(bool Parked, bool Instant=false);
    UFUNCTION(BlueprintCallable, Category="Wayfarer") void SetLanding(bool Parked, bool Instant=false);
    UFUNCTION(BlueprintCallable, Category="Wayfarer") void SetDoor(int32 Door, bool Open);
    UFUNCTION(BlueprintCallable, Category="Wayfarer") void SetLift(float HeightMetres, float GateMetres);
    UFUNCTION(BlueprintCallable, Category="Wayfarer") void SetEntryGate(float Value);
    UFUNCTION(BlueprintPure, Category="Wayfarer") bool IsReady() const { return Ready; }
    UFUNCTION(BlueprintPure, Category="Wayfarer") bool BoardingReady() const { return Docked && Extension>=.9999f; }
    UFUNCTION(BlueprintPure, Category="Wayfarer") float GetExtension() const { return Extension; }
    UFUNCTION(BlueprintPure, Category="Wayfarer") bool Stowed() const { return Extension<=.0001f; }
    USceneComponent* Resolve(const FString& Id) const;
    bool InitializeBindings();
    void Advance(float Delta, const FVector* PersonFeet=nullptr, const FVector* CrewFeet=nullptr);
    TArray<AActor*> DoorActors() const;
    virtual void Tick(float DeltaSeconds) override;
    // Source Unity metres to UE centimetres, shared by route audits and character.
    static FVector Unity(float X,float Y,float Z) { return FVector(Z,X,Y)*100.; }
protected:
    virtual void BeginPlay() override;
private:
    TMap<FString,USceneComponent*> Nodes;
    TMap<FString,USceneComponent*> SourceNodes;
    struct FContact { TWeakObjectPtr<UPrimitiveComponent> Component; bool Blocks; bool Mechanism; };
    TArray<FContact> Contacts;
    TSharedPtr<FJsonObject> Motion, Boarding, Freight;
    bool Ready=false, Docked=true, Landed=true;
    float Extension=1, Landing=1, Lift=-1.635f, Gate=0, Entry=0;
    float Doors[2]={0,0}; bool Requested[2]={false,false};
    void Pose();
    void LandingPose();
    void ApplyCollision();
    void Ram(const TArray<TSharedPtr<FJsonValue>>& Ids,USceneComponent* Parent,const FVector& Start,const FVector& End,float Length);
};
