#pragma once
#include "Commandlets/Commandlet.h"
#include "Mining280Preview.generated.h"
UCLASS()
class UMining280PreviewCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UMining280PreviewCommandlet();
    virtual int32 Main(const FString& Params) override;
};
