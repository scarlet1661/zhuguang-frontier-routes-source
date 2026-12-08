#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerFontInstallCommandlet.generated.h"
UCLASS()
class UWayfarerFontInstallCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerFontInstallCommandlet();
    virtual int32 Main(const FString& Params) override;
};
