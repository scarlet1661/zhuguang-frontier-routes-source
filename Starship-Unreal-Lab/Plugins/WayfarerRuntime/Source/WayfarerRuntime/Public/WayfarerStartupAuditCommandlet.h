#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "WayfarerStartupAuditCommandlet.generated.h"
UCLASS()
class WAYFARERRUNTIME_API UWayfarerStartupAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerStartupAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
