#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerQingheQACommandlet.generated.h"
UCLASS()
class UWayfarerQingheQACommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerQingheQACommandlet();
    virtual int32 Main(const FString& Params) override;
};
