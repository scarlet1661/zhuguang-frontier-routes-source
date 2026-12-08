#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "WayfarerWorld276AuditCommandlet.generated.h"
UCLASS()
class UWayfarerWorld276AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerWorld276AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
