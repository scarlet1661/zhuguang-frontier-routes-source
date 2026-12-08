#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerGameplayAuditCommandlet.generated.h"
UCLASS()
class UWayfarerGameplayAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerGameplayAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
