#ifndef WAYFARER_HELM104
#define WAYFARER_HELM104
// ZG-DESK-104. What the pilot needs beside WayfarerFlight.h. The header stays as it is, because the
// binary-only build takes new .cpp bodies and no headers. Transient, nothing in here is ever saved.
struct FKeys104
{
    FVector3f Drift104=FVector3f::ZeroVector; // Sideways and climb keys, beside the main drive.
    float Ease104=99.f;                       // m/s these keys may give so far, after a change of hands.
    bool Waits104=false,Yield104=false,Halt104=false;
    int32 Over104=0;                          // Which way round the traffic: 1 above, -1 below, 0 not decided.
    int32 Way104=0;                           // A route of the older kind: 1 on its clock, 2 back to it, 3 by hand, 0 at rest.
    double Pace104=0.;                        // The rate of that clock, 0 to 1. By hand and on the way back m/s.
    double Lift104=0.;                        // By hand out there: what the climb key gives, m/s.
};
FKeys104& Keys104(const FWayfarerFlight& F);
// One flight in the pilot's hands, under the names it has in FWayfarerFlight.
struct FHelm104
{
    FWayfarerFlight& F;
    float &Clock,&ManualThrottle;
    FVector3f& DockMotionDirection;
    const TMap<FString,FWayfarerSurfaceProfile>& Surfaces;
    const TFunction<bool(FVector3f,FVector3f)>& SurfaceClearance;
    const TFunction<bool(const FWayfarerFlightSnapshot&,const FWayfarerFlightSnapshot&)>& SurfaceHullClearance;
    FKeys104& Keys=Keys104(F);
    FVector3f& Drift104=Keys.Drift104;
    float& Ease104=Keys.Ease104;
    bool &Waits104=Keys.Waits104,&Yield104=Keys.Yield104,&Halt104=Keys.Halt104;
    int32& Over104=Keys.Over104;
    FWayfarerFlightSnapshot& State=F.State;
    float &Speed=F.Speed,&MainDriveOrder=F.MainDriveOrder;
    bool &Cruise=F.Cruise,&Docking=F.Docking;
    FString &Leg=F.Leg,&Notice=F.Notice,&StopReason=F.StopReason,&SurfacePhase=F.SurfacePhase;
    const FString &Destination=F.Destination,&OriginPort=F.OriginPort;
    const float& PropulsionLimit=F.PropulsionLimit;
    const bool& SaveFailed=F.SaveFailed;

    static FVector3f Port(const FString& Id){return FWayfarerFlight::Port(Id);}
    FVector3f Forward() const {return F.Forward();}
    bool LocalSafe(FVector3f P) const {return F.LocalSafe(P);}
    bool IsSurface(const FString& Id) const {return Surfaces.Contains(Id);}
    bool Checkpoint(){return F.Checkpoint();}
    // What the ship really does, whoever flies.
    FVector3f Velocity104() const {return (DockMotionDirection.IsZero()?Forward():DockMotionDirection)*Speed;}
    void Course104(FVector3f V);
    void Beat104(float Delta);
    bool Indoors104() const;
    bool Free104(const FWayfarerFlightSnapshot& Next) const;
    FWayfarerFlightSnapshot Level104(float Yaw,float Delta) const;
    bool Settle104(FWayfarerFlightSnapshot Next,FVector3f Goal,float Delta);
    void Barred104();
    void Checked104();
    bool Begin104(FVector3f Along,float Length,float Cap,float Accel,float Yaw,float Delta,bool Final=false);
    void Hold104(float Delta);
    void Face104(float Yaw,float Delta);
    bool Leg104(FVector3f Target,float Yaw,float Cap,float Accel,float Delta);
    void Regain104(FVector3f Fix,bool Direct,float Yaw,float Delta);
    bool Column104(float Offset,bool Cleared,float Delta);
    int32 Lane104(FVector3f P,FString& Label,bool BoardingStowed,float Delta);
    bool Recover104(float Delta);
    bool Enters104(FVector3f P) const;
    FVector3f Doorstep104(FVector3f Before,FVector3f Step,float Delta);
};
// For member functions of the flight and of the gameplay: they may see what is handed over here.
#define HELM104(X) FHelm104{X,X.Clock,X.ManualThrottle,X.DockMotionDirection,X.Surfaces,X.SurfaceClearance,X.SurfaceHullClearance}
#endif
