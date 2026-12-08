#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerQingheR5QACommandlet.generated.h"
UCLASS()
class UWayfarerQingheR5QACommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerQingheR5QACommandlet();
    virtual int32 Main(const FString& Params) override;
};
