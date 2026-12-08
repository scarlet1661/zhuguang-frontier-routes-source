#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerCabinAuditCommandlet.generated.h"
UCLASS()
class UWayfarerCabinAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerCabinAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
