#pragma once
#include "CoreMinimal.h"

namespace WFRobot
{
    // Visual state at the measured engineering berth. The job owns all repair outcomes.
    struct FBenchMotion
    {
        bool Active=false, Releasing=false;
        double Work=0, Observe=0, Pan=0;
        void AtBench(double Dt,bool Authorized);
        void Release(double Dt);
    private:
        double ParkTime=0, WorkTime=0, ReleaseTime=0, MastTime=0;
        double FromWork=0, FromObserve=0, FromPan=0, ReleaseSpeed=0;
    };
}
