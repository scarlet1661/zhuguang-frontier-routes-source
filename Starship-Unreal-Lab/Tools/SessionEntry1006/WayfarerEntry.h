#pragma once

#include "CoreMinimal.h"

class UWorld;
namespace WFEntry
{
    void Install();
    void Show();
    void Shutdown();
    void Dismiss();
    bool IsCovering();
    void Advance(UWorld* World, bool ViewReady, bool ReducedMotion);
    bool WriteOpeningCapture(const FString& Directory);
    double OpeningHold();
    double SinceFirstPresent();
    FString GatewayState();
}

