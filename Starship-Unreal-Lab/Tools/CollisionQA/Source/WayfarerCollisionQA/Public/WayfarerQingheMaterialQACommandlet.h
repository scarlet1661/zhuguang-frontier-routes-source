#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerQingheMaterialQACommandlet.generated.h"
UCLASS()
class UWayfarerQingheMaterialQACommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerQingheMaterialQACommandlet();
    virtual int32 Main(const FString& Params) override;
};
