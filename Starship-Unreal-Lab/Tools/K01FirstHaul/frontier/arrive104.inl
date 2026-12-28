// ZG-DESK-104. While somebody still waits on the way the ship stays on its route, even if the pilot
// flies on by hand all the way to the station. The doorway is as shut out there as in the port.
static bool Shut104(const WFTransit::FPlan& P,const WFTransit::FState& From,const WFTransit::FState& To)
{
    if(P.Route.Destination!=TEXT("haven")||WFTransit::Context(P,To)!=P.Route.Destination)return false;
    const auto& F=WFStellar::Find(P.Route.Destination)->Frame;
    const FVector3d A=F.ToLocal(WFTransit::Position(P,From)),B=F.ToLocal(WFTransit::Position(P,To));
    FString Label;
    return FMath::Abs(A.Z)>72.&&FMath::Abs(B.Z)<=72.&&FMath::Abs(B.X)<=34.&&FMath::Abs(B.Y)<=36.&&WFLane::Permit104(Label)!=2;
}
// A ship turned back on the way flies a route of the older kind: a place for every second, and no speed in its
// record. A key, X and C used to stop and start it within one frame, from up to 3.7 km/s. Its clock is wound
// down and up instead, and route and pilot take turns at rest. Nothing of this is saved.
static WFTransit::FStep Wind104(FKeys104& K,const WFTransit::FPlan& P,const WFTransit::FState& From,double Delta,FVector3f Input,bool AtHelm,double Limit,float Vertical)
{
    const bool Hand=AtHelm&&(!Input.IsNearlyZero()||Vertical!=0.f),Fly=From.Running&&!Hand;
    if(K.Way104==0){K.Way104=!Fly?3:From.Offset.IsNearlyZero(.001)?1:2;K.Pace104=Fly?0.:From.Speed;K.Lift104=0.;}
    auto S0=From;WFTransit::FStep R;
    if(K.Way104==3){
        // X and C take the speed out of the record. The ship still has it.
        const bool Stops=Fly||(!Hand&&From.Speed<K.Pace104),Brakes=Stops||!AtHelm;
        K.Lift104=FMath::Clamp(Brakes?0.:FMath::Clamp(double(Vertical),-1.,1.)*20.,K.Lift104-60.*Delta,K.Lift104+60.*Delta);
        S0.Running=false;S0.Speed=K.Pace104;
        R=WFTransit::Pilot(P,S0,Delta,Brakes?FVector3f(0,0,-1):Input,true,Limit,float(K.Lift104/20.));
        K.Pace104=R.State.Speed;
        if(Stops)R.State.Speed=0.;
    }else{
        double Time;
        if(K.Way104==1){
            // Two seconds between rest and the full rate, on the curve of every other route.
            const double T=K.Pace104=FMath::Clamp(K.Pace104+(Fly?.5:-.5)*Delta,0.,1.);
            Time=Delta*T*T*T*(10.+T*(6.*T-15.));
        }else{
            // Straight back to the route at the drive's own limit, and to rest on it.
            const double Left=From.Offset.Size(),V=K.Pace104,Half=30.*Delta;
            const double Stop=FMath::Sqrt(FMath::Max(0.,Half*Half+60.*(2.*Left-V*Delta)))-Half;
            K.Pace104=Fly?FMath::Min3(180.,V+60.*Delta,FMath::Max(0.,Stop)):FMath::Max(0.,V-60.*Delta);
            double Go=.5*(V+K.Pace104)*Delta;
            if(Left<=Go+.001){Go=Left;K.Pace104=0.;}
            Time=Go/180.;
        }
        S0.Running=true;S0.Speed=0.;
        R=WFTransit::Advance(P,S0,Time);
        if(!R.JustCompleted&&!R.Blocked)R.State.Running=Fly;
    }
    if(K.Way104==3&&Fly&&!R.Blocked)R.State.Running=true;
    if((K.Pace104<=0.&&K.Lift104==0.)||R.Blocked||R.JustCompleted)K.Way104=0;
    R.Consumed=Delta;
    return R;
}
// Flown by hand past the end of its route, the ship is in the port's own space: the
// doorway rule and the way back to the lane begin here, not after one more return to the route.
// 0: not there yet. 1: this step is done. -1: the record was refused.
static int32 Arrive104(FWayfarerGameplay& G,FHelm104 Helm104,const WFTransit::FPlan& P,const WFTransit::FState& S0)
{
    const FString Port=P.Route.Destination;
    auto& K=Helm104.Keys;
    if(Port!=TEXT("haven")||(S0.Smooth?S0.Smooth->Mode!=WFSmoothFlight::EMode::Manual:S0.Running||K.Way104!=3)||WFTransit::Context(P,S0)!=Port||
       !In(WFSecurity::Phase(G.Session.Data()),{"","clear","await","resolved"}))return 0;
    const auto& F=WFStellar::Find(Port)->Frame;
    const FVector3d At=F.ToLocal(WFTransit::Position(P,S0));
    FVector3d V;
    if(S0.Smooth)V=S0.Smooth->Velocity;
    else{
        // By hand an older route moves the ship in the axes of the port this part of the way belongs to.
        const auto& O=WFStellar::Find(S0.Elapsed<P.EscapeSeconds+P.Route.Duration()?P.Route.Origin:Port)->Frame;
        V=((O.Right*-FMath::Sin(S0.Yaw)-O.Back*FMath::Cos(S0.Yaw))*FMath::Cos(S0.Pitch)+O.Up*FMath::Sin(S0.Pitch))*K.Pace104+O.Up*K.Lift104;
    }
    const FVector3f Way(V.Dot(F.Right),V.Dot(F.Up),V.Dot(F.Back));
    const double Side=P.Exit.Z<0.?1.:-1.,Inward=FMath::Max(0.,Way.Z*Side);
    // A fast ship comes earlier: in front of the doorway the rule needs the whole braking distance.
    if((At.Z-P.Exit.Z)*Side<2.&&Inward*Inward<28.*FMath::Max(0.,FMath::Abs(At.Z)-72.))return 0;
    if((S0.Smooth&&FMath::Abs(FMath::DegreesToRadians(float(WFSmoothFlight::Rotation(P,S0,Port).Rotator().Pitch)))>.8f)||At.Size()>=18000.)return 0;
    if(!G.CheckpointNavigation())return 1;
    if(!G.Session.FinishStellarTransfer())return -1;
    auto& Flight=G.Flight;
    Flight.State=FWayfarerSession::FlightFrom(G.Session.Data());G.RefreshFlight();
    Flight.SurfacePhase.Reset();Flight.Cruise=Flight.Docking=false;Helm104.Drift104=FVector3f::ZeroVector;K.Way104=0;
    Helm104.Course104(Way);Helm104.ManualThrottle=FMath::Clamp(FVector3f::DotProduct(Way,Flight.Forward()),0.f,Flight.PropulsionLimit);Helm104.Ease104=0.f;
    return 1;
}
