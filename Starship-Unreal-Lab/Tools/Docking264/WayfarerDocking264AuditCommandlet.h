#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerDocking264AuditCommandlet.generated.h"
UCLASS()
class UWayfarerDocking264AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerDocking264AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
