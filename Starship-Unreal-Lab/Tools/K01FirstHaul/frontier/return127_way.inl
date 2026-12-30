// ZG-DESK-127, T0099. The way back to the route over the land. Heights are metres over the level of the surface ports.
// The highest ground with 40 m round it for the hull. Up is the direction from the planet's centre.
double Ground127(const WFStellar::FBody& Body,FVector3d Up,double* Away=nullptr){
    static const WFStellar::FLocation* const Ports[]={WFStellar::Find(TEXT("agri_surface")),WFStellar::Find(TEXT("mine_surface"))};
    for(int32 I=0;I<2;++I)if(Ports[I]&&Ports[I]->Body==Body.Id){
        const auto At=Ports[I]->Frame.ToLocal(Body.Center+Up*(Body.Radius+1000.));
        if(Away)*Away=At.Size()-11200.*1.5;
        if(At.Y<-3000.||FMath::Max(FMath::Abs(At.X),FMath::Abs(At.Z))>=11200.)break;
        // The yards round the pads are up to 35 m high. The planet falls away from the plane of the pad.
        return FMath::Max(WFLand127::Top(I==1,-At.Z,At.X,40.),At.Size()<450.?35.:-100.)-At.Y;
    }
    return 6.; // The highest foundation of WFPlanetSurface. The planet is drawn eight metres lower.
}
// Metres over the highest ground below.
double Above127(FVector3d At){
    double Least=1.e12;
    for(const auto& Body:WFStellar::Bodies()){
        const auto D=At-Body.Center;const double Up=D.Size()-Body.Radius-1000.;
        if(Up<Least)Least=Up-(Up<3000.?Ground127(Body,D.GetSafeNormal()):6.);
    }
    return Least;
}
// A straight way is free when it is nowhere closer to the ground than Room, or than its own two ends where they are closer.
bool Free127(FVector3d A0,FVector3d B0,double Room){
    const double First=Above127(A0),Last=Above127(B0),Far=(B0-A0).Size();
    for(double S0=0;;){
        const double Here=Above127(S0<Far?A0+(B0-A0)*(S0/Far):B0);
        if(Here<FMath::Max(FMath::Min3(Room,First+.05*S0,Last+.05*(Far-S0))-5.,FMath::Min3(0.,First,Last)))return false;
        if(S0>=Far)return true;
        S0+=FMath::Max(25.,Here-1300.); // Higher than every hill: nothing can come close before that.
    }
}
bool Straight127(FVector3d A0,FVector3d B0){return Above127(A0)>0&&Free127(A0,B0,60.);}
// The stop before the way back ends clear of the ground. If the ordinary one does not, it is a harder one. Beside or under
// the ground the ship stops where it is.
bool Stops127(const FControl& C,FVector3d End){
    const double Now=Above127(C.Position);
    return Now>0?Above127(End)>=FMath::Min(15.,Now*.5)&&Free127(C.Position,End,15.):(End-C.Position).Size()<10.;
}
double Stop127(const FControl& C){
    for(double T=FMath::Max(2.,1.875*C.Velocity.Size()/60.);;T=FMath::Max(.5,T*.8))
        if(T<=.5||Stops127(C,C.Position+C.Velocity*(T*.5)))return T;
}
// So many metres at no more than 90 m/s, five seconds from rest to full speed.
struct FLeg127{
    double Far=0,Speed=0,Ramp=1,Time=0;
    FLeg127(double D=0){if(D>1e-9){Far=D;Speed=FMath::Min(90.,FMath::Sqrt(D*18.));Ramp=D<450.?D/Speed:5.;Time=D/Speed+Ramp;}}
    double At(double T) const{return T<=0?0:T>=Time?Far:T<Ramp?Speed*Ramp*Integral(T/Ramp):Time-T<Ramp?Far-Speed*Ramp*Integral((Time-T)/Ramp):Speed*(T-Ramp*.5);}
    double Pace(double T) const{return T<=0||T>=Time?0:Speed*Ease(FMath::Min(T,Time-T)/Ramp);}
};
// Up from A, along the curve of the planet, down to B. The end of the climb and the beginning of the descent may overlap the
// crossing. Four recorded values fix all of it: both ends, the height over the port's level (StartRate) and the whole time.
struct FWay127{
    FVector3d Center,From,Side;double Low=0,High=0,Top=0,Angle=0,CrossAt=0,SinkAt=0;FLeg127 Climb,Cross,Sink;const WFStellar::FBody* Body=nullptr;
    FWay127(FVector3d A0,FVector3d B0,double Height){
        for(const auto& X:WFStellar::Bodies())if(!Body||(A0-X.Center).Size()-X.Radius<(A0-Body->Center).Size()-Body->Radius)Body=&X;
        Center=Body->Center;const auto U=A0-Center,V0=B0-Center;Low=U.Size();High=V0.Size();From=U/Low;
        const auto Wide=V0-From*V0.Dot(From);Angle=FMath::Atan2(Wide.Size(),V0.Dot(From));
        Side=Wide.Size()>1e-6?Wide.GetSafeNormal():From.Cross(FMath::Abs(From.Z)<.9?FVector3d::ZAxisVector:FVector3d::XAxisVector).GetSafeNormal();
        Top=Body->Radius+1000.+Height;Climb=FLeg127(Top-Low);Cross=FLeg127(Top*Angle);Sink=FLeg127(Top-High);
    }
    double Longest() const{return Climb.Time+Cross.Time+Sink.Time;}
    // How much of climb and descent overlaps the crossing follows from the time it takes. The descent begins after the climb.
    bool Take(double Length){
        const double Stand=Climb.Time+Sink.Time,Share=Stand>1e-3?(Longest()-Length)/Stand:0.;
        CrossAt=(1-Share)*Climb.Time;SinkAt=CrossAt+Cross.Time-Share*Sink.Time;
        return Top>=FMath::Max(Low,High)-1e-4&&Share>-1e-9&&Share<1+1e-9&&SinkAt>Climb.Time-1e-6&&FMath::Abs(SinkAt+Sink.Time-Length)<1e-6;
    }
    double Turned(double T) const{return Cross.At(T-CrossAt)/Top;}
    void At(double T,FVector3d& Pos,FVector3d& Vel,FVector3d& Ahead,FVector3d& Up) const{
        const double R=Low+Climb.At(T)-Sink.At(T-SinkAt),W=Turned(T),S0=FMath::Sin(W),C0=FMath::Cos(W);
        Up=From*C0+Side*S0;Ahead=Side*C0-From*S0;
        Pos=Center+Up*R;Vel=Up*(Climb.Pace(T)-Sink.Pace(T-SinkAt))+Ahead*(R*Cross.Pace(T-CrossAt)/Top);
    }
    FQuat4d Level(double T) const{FVector3d Pos,Vel,Ahead,Up;At(T,Pos,Vel,Ahead,Up);return Quat(Ahead,Up);}
    // The bow turns into the way with the climb and into the route with the descent, on a short way straight into the route.
    // The two ends settle both turns. Looked up anew in every frame, half a turn would keep changing sides.
    FQuat4d Bow(double T,double Length,FQuat4d First,FQuat4d Last) const{
        const double In=FMath::Max(10.,Climb.Time),Out=FMath::Max(10.,Sink.Time);const auto Still=FQuat4d::Identity;
        if(Length<In+Out||Cross.Far<100.)return FQuat4d::Slerp(First,Last,Ease(T/Length));
        return Level(T)*FQuat4d::Slerp(Still,Level(Length).Inverse()*Last,Ease(1-(Length-T)/Out))*FQuat4d::Slerp(Level(0).Inverse()*First,Still,Ease(T/In));
    }
};
bool Plan127(FVector3d A0,FVector3d B0,double& Height,double& Length){
    const FWay127 Line(A0,B0,0.);const auto& Body=*Line.Body;const double Level=Body.Radius+1000.;
    // 150 m over the highest ground on the way, and never lower than either end.
    Height=FMath::Max(Line.Low,(B0-Body.Center).Size())-Level;
    for(double S0=0,Far=Line.Angle*Level;;){
        const double W=FMath::Min(S0,Far)/Level;double Away=0;
        Height=FMath::Max(Height,Ground127(Body,Line.From*FMath::Cos(W)+Line.Side*FMath::Sin(W),&Away)+150.);
        if(S0>=Far)break;S0+=FMath::Max(25.,Away);
    }
    FWay127 Way(A0,B0,Height);
    const double Stand=Way.Climb.Time+Way.Sink.Time,Most=FMath::Min(1.,Way.Cross.Time/FMath::Max(Stand,1e-3));
    // As slanting as the land allows. Straight up, across and straight down is always free.
    for(double Share=1.;;Share-=.25){
        Length=Way.Longest()-Most*Share*Stand;
        if(Length<2.||Length>1.e8||!Way.Take(Length))return false;
        bool Open=true;FVector3d Pos,Vel,Ahead,Up;
        for(double T=0;Share>0&&Open&&T<Length;T+=.25){
            if(T>Way.Climb.Time&&T<Way.SinkAt)T=Way.SinkAt;
            const double W=Way.Turned(T);
            if(FMath::Min(W,Way.Angle-W)*Way.Top<25.)continue; // Over one of the two ends.
            Way.At(T,Pos,Vel,Ahead,Up);Open=Above127(Pos)>=40.;
        }
        if(Open)return true;
    }
}
