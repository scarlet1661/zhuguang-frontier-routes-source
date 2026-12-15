#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "FirstHaulFrame.generated.h"
class UStaticMesh;
UCLASS()
class UFirstHaulFrame : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="First haul")
    static int32 Recess(UStaticMesh* Frame, const TArray<FVector>& Corners, int32 Removed, bool bCut);
    UFUNCTION(BlueprintCallable, Category="First haul")
    static int32 BedLiner(UStaticMesh* Frame, const TArray<FVector>& Old, const TArray<FVector>& NewPositions, const TArray<FVector>& Tabs, bool bChange);
};
