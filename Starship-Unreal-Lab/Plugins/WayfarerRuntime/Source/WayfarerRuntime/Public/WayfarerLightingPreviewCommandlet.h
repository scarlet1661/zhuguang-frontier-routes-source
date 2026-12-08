#pragma once
#include "Commandlets/Commandlet.h"
#include "WayfarerLightingPreviewCommandlet.generated.h"

// Fixed QA-only rendering path. No editor viewport, native window or OS input.
UCLASS()
class UWayfarerLightingPreviewCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWayfarerLightingPreviewCommandlet();
    virtual int32 Main(const FString& Params) override;
};
