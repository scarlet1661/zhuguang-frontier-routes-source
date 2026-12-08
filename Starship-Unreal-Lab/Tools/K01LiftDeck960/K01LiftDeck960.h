#pragma once
#include "CoreMinimal.h"

namespace K01LiftDeck
{
    constexpr double GroundStopCm = -154.45;
    constexpr double DockCm = -163.5;
    constexpr double BridgeLength = 56.;
    constexpr double ExtendedPivotY = 82.14;
    constexpr double HeelTop = .74;
    constexpr double StowedTop = -2.3;
    constexpr double Drop = 9.53;
    constexpr double PinY=1.3, PinZ=-.9;
    inline double OpenAngle()
    {
        const double Arm=BridgeLength-PinY;
        return FMath::Asin((Drop+PinZ)/FMath::Sqrt(Arm*Arm+PinZ*PinZ))+FMath::Atan2(-PinZ,Arm);
    }
    inline double Phase(double X,double A,double B)
    {
        const double T=FMath::Clamp((X-A)/(B-A),0.,1.);
        return T*T*(3.-2.*T);
    }
    inline double Deployment(double DemandCm)
    {
        return FMath::Clamp((-133.5-DemandCm)/30.,0.,1.);
    }
    inline double HeightCm(double DemandCm)
    {
        if(DemandCm<=-131.)return GroundStopCm;
        if(DemandCm>=-110.)return DemandCm;
        return FMath::Lerp(GroundStopCm,-110.,(DemandCm+131.)/21.);
    }
    inline double CargoOffsetCm(const FVector& P,double DemandCm)
    {
        if(FMath::Abs(P.X)>95. || P.Y<562.)return 0.;
        if(P.Y<=726.)return HeightCm(DemandCm)+1.-DemandCm;
        if(Deployment(DemandCm)<.999 || FMath::Abs(P.X)>70.)return 0.;
        const double A=OpenAngle(), LocalY=P.Y-644.-ExtendedPivotY-PinY;
        if(LocalY>(BridgeLength-PinY)*FMath::Cos(A)-PinZ*FMath::Sin(A))return 0.;
        return GroundStopCm+HeelTop+PinZ-LocalY*FMath::Tan(A)-PinZ/FMath::Cos(A)-DockCm;
    }
}

