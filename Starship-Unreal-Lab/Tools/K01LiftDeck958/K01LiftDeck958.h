#pragma once
#include "CoreMinimal.h"

namespace K01LiftDeck
{
    // Relative to the K-01 root. The rigid 10 cm deck rests 0.05 cm above the dock.
    constexpr float GroundStopCm = -154.45f;
    inline double CargoOffsetCm(const FVector& Location, double NominalLiftCm)
    {
        if (FMath::Abs(Location.X) > 95. || Location.Y < 562. || Location.Y > 726.)
            return 0.;
        const double Tongue = FMath::Clamp((Location.Y - 670.) / 48., 0., 1.);
        const double Across = FMath::Clamp((83. - FMath::Abs(Location.X)) / 11., 0., 1.);
        return FMath::Max(0., double(GroundStopCm) - NominalLiftCm - 9.8 * Tongue * Across);
    }
}
