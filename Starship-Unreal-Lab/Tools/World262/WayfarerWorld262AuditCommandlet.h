#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerWorld262AuditCommandlet.generated.h"
UCLASS()
class UWayfarerWorld262AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerWorld262AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
