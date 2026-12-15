#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "FirstHaulLamp.generated.h"
class AActor;

UCLASS()
class UFirstHaulLamp : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="First haul")
    static AActor* ReplaceFixture(AActor* Previous, AActor* Source);
};
