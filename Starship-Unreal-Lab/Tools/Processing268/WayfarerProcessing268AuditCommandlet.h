#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerProcessing268AuditCommandlet.generated.h"
UCLASS()
class UWayfarerProcessing268AuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerProcessing268AuditCommandlet();
    virtual int32 Main(const FString& Params) override;
};
