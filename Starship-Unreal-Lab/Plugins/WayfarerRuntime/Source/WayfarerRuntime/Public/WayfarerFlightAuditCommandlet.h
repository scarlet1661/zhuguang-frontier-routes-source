#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "WayfarerFlightAuditCommandlet.generated.h"
UCLASS()
class WAYFARERRUNTIME_API UWayfarerFlightAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerFlightAuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
