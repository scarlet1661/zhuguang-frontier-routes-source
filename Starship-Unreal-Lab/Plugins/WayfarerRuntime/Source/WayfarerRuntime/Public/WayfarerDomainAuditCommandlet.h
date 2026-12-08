#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerDomainAuditCommandlet.generated.h"
UCLASS()
class UWayfarerDomainAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerDomainAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
