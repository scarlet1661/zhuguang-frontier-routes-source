#pragma once
#include "CoreMinimal.h"
#include "WayfarerData.h"

// MAIN238: transient adapter for the accepted MAIN236 mechanism. No save data,
// actor movement, collision mutation or asset installation lives in this layer.
namespace WFRobot
{
    constexpr double WheelRadiusCm=12.1951, SpeedCmS=47.89;
    void MeasureWheels(const FVector& From,double FromYaw,const FVector& To,double ToYaw,double (&Steering)[4],double (&Distance)[4]);
    struct FRequest
    {
        bool Valid=false, Frozen=true, HasJob=false, AtHome=false;
        bool WantsMove=false, Blocked=false, Yielding=false;
    };
    struct FPose
    {
        double Fold=0, MastOffsetCm=0, SensorPan=0, SensorTilt=0;
        // UE body-frame yaw, wheel roll about reflected +Y; fl/fr/bl/br.
        double SteerDegrees[4]={}, WheelRadians[4]={};
        bool Frozen=true, CanMove=false, WaitingClearance=false, InvalidMotion=false;
    };
    class FState
    {
    public:
        const FPose& Pose() const {return Output;}
        void Reset(const FVector& Feet,double YawDegrees);
        // Call after actual swept motion, never with requested velocity. Resume
        // consumes the current baseline, so paused time cannot spin the wheels.
        void Observe(const FVector& Feet,double YawDegrees,double Delta,bool Frozen);
        // Clearance is an explicit caller proof, false until P1 sweep validation.
        // A future robot mover must check CanMove before translation OR turning;
        // true means shape-ready to attempt the EXISTING swept mover, not clear space.
        void Advance(const FRequest& Request,double Delta,bool FoldClear=false,
                     bool UnfoldClear=false,double ScanPan=0,double ScanTilt=0);
    private:
        FPose Output;
        FVector Previous=FVector::ZeroVector;
        double PreviousYaw=0, LastDistance=0, LastTurn=0;
        double ScanEntryPan=0, ScanEntryTilt=0, TravelSteer[4]={};
        bool Bound=false, ScanCaptured=false;
        void Compose();
    };
    WFData::Map Audit();
}
