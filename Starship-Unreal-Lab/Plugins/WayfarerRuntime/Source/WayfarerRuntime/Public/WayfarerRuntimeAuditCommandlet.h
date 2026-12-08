#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "WayfarerRuntimeAuditCommandlet.generated.h"
UCLASS()
class WAYFARERRUNTIME_API UWayfarerRuntimeAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerRuntimeAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
