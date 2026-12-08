#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerSaveAuditCommandlet.generated.h"
UCLASS()
class UWayfarerSaveAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerSaveAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
