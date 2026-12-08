#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerCamera263AuditCommandlet.generated.h"
UCLASS()
class UWayfarerCamera263AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerCamera263AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
