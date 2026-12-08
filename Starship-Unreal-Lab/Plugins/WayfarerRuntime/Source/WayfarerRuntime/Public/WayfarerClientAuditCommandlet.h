#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerClientAuditCommandlet.generated.h"
UCLASS()
class UWayfarerClientAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerClientAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
