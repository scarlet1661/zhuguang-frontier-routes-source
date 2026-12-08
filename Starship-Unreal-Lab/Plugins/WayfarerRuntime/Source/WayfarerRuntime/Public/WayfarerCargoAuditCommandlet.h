#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerCargoAuditCommandlet.generated.h"
UCLASS()
class UWayfarerCargoAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerCargoAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
