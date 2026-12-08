#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "WayfarerWorld261AuditCommandlet.generated.h"
UCLASS()
class UWayfarerWorld261AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerWorld261AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
