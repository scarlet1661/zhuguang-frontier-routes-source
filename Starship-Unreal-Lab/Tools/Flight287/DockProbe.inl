// Only inserted in the isolated commandlet. Exercise the actual Tick and sweeps.
List DockProbes;
for(const float Dt:{1.f/120,1.f/30,.1f,.3f}){
    FWayfarerFlight F;F.Destination=TEXT("relay");F.State.Dock.Empty();F.State.SceneContext=F.Destination;
    const auto Pad=FWayfarerFlight::Port(F.Destination);F.State.Position=Pad+FVector3f(0,0,-120);
    F.Persist=[](const FWayfarerFlightSnapshot&,bool){return true;};F.Docking=true;
    double Time=0,First=-1,At20=-1,At5=-1,LastSpeed=0,MaxSpeed=0,MaxRise=0,MaxFall=0;
    bool Progress=true;int Frames=0;
    while(Frames++<3000 && F.State.Dock.IsEmpty()){
        const auto Before=F.State.Position;const auto PriorSpeed=F.Speed;
        F.Tick(Dt,true);const double Left=F.Distance();
        if(First<0)First=F.Speed;
        if(At20<0 && Left<20)At20=F.Speed;
        if(At5<0 && Left<5)At5=F.Speed;
        Progress&=(F.State.Position.Z>=Before.Z && F.State.Position.Z<=Pad.Z && F.StopReason.IsEmpty());
        MaxSpeed=FMath::Max(MaxSpeed,double(F.Speed));MaxRise=FMath::Max(MaxRise,double(F.Speed-PriorSpeed)/Dt);
        MaxFall=FMath::Max(MaxFall,double(PriorSpeed-F.Speed)/Dt);
        if(F.State.Dock.IsEmpty())LastSpeed=F.Speed;
        Time+=Dt;
    }
    const bool Landed=F.State.Dock==F.Destination&&F.State.Position==Pad&&F.Speed==0;
    Check(TEXT("clean atomic berth and monotone positions ")+FString::SanitizeFloat(Dt),Landed&&Progress);
    DockProbes.Add(V(Make({{"dt",Dt},{"seconds",Time},{"firstSpeed",First},{"at20",At20},{"at5",At5},
        {"maxSpeed",MaxSpeed},{"lastSpeed",LastSpeed},{"maxRise",MaxRise},{"maxFall",MaxFall},{"landed",Landed}})).Data);
}
{
    FWayfarerFlight F;F.State.Dock.Empty();F.Destination=TEXT("relay");F.State.SceneContext=F.Destination;
    const auto Pad=FWayfarerFlight::Port(F.Destination);F.State.Position=Pad+FVector3f(0,0,-15);
    bool Obstruct=true,SaveOK=true;int Rejected=0;F.CanTravel=true;
    F.ConfigureSurfacePort(WFSurface::AgriculturalProfile(),[](FVector3f,FVector3f){return true;},
        [&](const FWayfarerFlightSnapshot&,const FWayfarerFlightSnapshot& Next){if(Obstruct&&(Next.Position-Pad).Size()<4){++Rejected;return false;}return true;});
    F.Persist=[&](const FWayfarerFlightSnapshot& S,bool){return S.Dock.IsEmpty()||SaveOK;};F.Docking=true;
    for(int I=0;I<200&&F.Docking;++I)F.Tick(.1,true);
    Check(TEXT("obstacle within braking zone rejects pose before docking"),Rejected==1&&F.Distance()>=4&&!F.Docking&&F.State.Dock.IsEmpty()&&F.StopReason==TEXT("collision_local"));
    Obstruct=false;SaveOK=false;Check(TEXT("C after clearance"),F.StartJourney(true,false));
    for(int I=0;I<200&&!F.SaveFailed;++I)F.Tick(.1,true);
    Check(TEXT("failed arrival write does not publish dock"),F.SaveFailed&&F.State.Dock.IsEmpty()&&F.Speed==0);
    SaveOK=true;Check(TEXT("C retries same berth without duplicate move"),F.StartJourney(true,false));
    for(int I=0;I<100&&F.State.Dock.IsEmpty();++I)F.Tick(.1,true);
    Check(TEXT("retried arrival persisted only at exact berth"),F.State.Dock==F.Destination&&F.State.Position==Pad);
}
