#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerPresentation265AuditCommandlet.generated.h"
UCLASS()
class UWayfarerPresentation265AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerPresentation265AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
