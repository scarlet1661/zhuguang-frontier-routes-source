#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerWorld269AuditCommandlet.generated.h"
UCLASS()
class UWayfarerWorld269AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerWorld269AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
