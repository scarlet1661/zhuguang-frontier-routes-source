#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerFlight275AuditCommandlet.generated.h"
UCLASS()
class UWayfarerFlight275AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerFlight275AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
