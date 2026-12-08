#pragma once
#include "Commandlets/Commandlet.h"
#include "Turret250Preview.generated.h"
UCLASS()
class UTurret250PreviewCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UTurret250PreviewCommandlet();
    virtual int32 Main(const FString& Params) override;
};
