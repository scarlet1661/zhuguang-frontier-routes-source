// ZG-DESK-104. The helm changes hands, the ship does not.
//
// There is one velocity, whoever flies. A leg of the automatic pilot begins with it:
// whatever does not point along the leg, or is faster than the leg allows here, is
// braked off first at the drive's own limit, and then the leg is measured again from
// where the ship is. Nothing in here is saved, every leg is read off the position.
//
// The right to enter is the port's and is asked for separately (WFLane::Permit104).
namespace WFHandover104 {
constexpr float Drive=20.f;  // m/s2, limit of the hand drive. No change of hands asks for more.
constexpr float Over=48.f;   // m above the lane, clear of waiting and of moving ships.
constexpr float Sill=72.f;   // m from the berth: 55 m of doorway and 17 m of hull. Nearer, part of the ship is in the door.
// The speed from which a leg can still stop at its end.
static float Room(float Length,float Accel){return FMath::Sqrt(2.f*Accel*FMath::Max(Length,0.f));}
// Harbour pace on short hops, a useful speed on a long way back.
static float Reach(float Length){return Length<=60.f?13.f:FMath::Min(160.f,FMath::Sqrt(169.f+20.f*(Length-60.f)));}
// Same envelope as FreightTravel.
static float Berthing(float Length){return Length>10.f?FMath::Sqrt(25.f+8.5f*(Length-10.f)):FMath::Max(.075f,5.f*FMath::Pow(FMath::Max(Length,0.f)*.1f,2.f/3.f));}
// One ship's lane home: its own waiting point, across to the centre line, then in.
static bool OnRow(FVector3f P,FVector3f Fix)
{
    const float X=P.X*(Fix.X<0.f?-1.f:1.f);
    return FMath::Abs(P.Y-Fix.Y)<=2.f&&FMath::Abs(P.Z-Fix.Z)<=2.f&&X>=-1.f&&X<=58.f;
}
// Drifted a little past our own point: nobody else has any business there.
static bool Beside(FVector3f P,FVector3f Fix)
{
    return FMath::Abs(P.X-Fix.X)<=8.f&&FMath::Abs(P.Y-Fix.Y)<=8.f&&P.Z>=Fix.Z-8.f&&P.Z<=Fix.Z+30.f;
}
static bool OnLine(FVector3f P,FVector3f Fix)
{
    return FMath::Abs(P.X)<2.f&&FMath::Abs(P.Y-Fix.Y)<=2.f&&P.Z>=Fix.Z-2.f&&P.Z<=2.f;
}
static bool Inside(FVector3f P){return FMath::Abs(P.X)<=17.f&&FMath::Abs(P.Z)<=55.f&&P.Y>=-2.3f&&P.Y<=15.f;}
// In front of our own doorway, no wall on either side.
static bool Ahead(FVector3f P){return FMath::Abs(P.X)<34.f&&FMath::Abs(P.Y)<34.f&&P.Z<=-Sill;}
// The box the harbour controller keeps free for the ship it has called in.
static bool Basin(FVector3f P){return FMath::Abs(P.X)<34.f&&FMath::Abs(P.Y)<36.f&&P.Z>=-225.f&&P.Z<-55.f;}
// The cruise pilot steers straight at the berth. That needs an open doorway ahead.
static bool Faces(FVector3f P,bool FrontOnly)
{
    const float X=FMath::Abs(P.X),Y=FMath::Abs(P.Y),Z=FMath::Abs(P.Z);
    if(Z<=55.f)return Inside(P);
    if(FrontOnly&&P.Z>0.f)return false;
    return (X<=15.f&&Y<=12.f)||(Z>=100.f&&FMath::Max(X,Y)<=FMath::Max(34.f,.35f*Z));
}
}

// One ship per process has a pilot. Another flight begins with a clean record.
FKeys104& Keys104(const FWayfarerFlight& F)
{
    static const FWayfarerFlight* Owner=nullptr;
    static FKeys104 Mine;
    if(Owner!=&F){Owner=&F;Mine=FKeys104();}
    return Mine;
}

bool FHelm104::Free104(const FWayfarerFlightSnapshot& Next) const
{
    return LocalSafe(Next.Position)&&(Surfaces.IsEmpty()||(SurfaceClearance&&SurfaceClearance(State.Position,Next.Position)))&&
        (!SurfaceHullClearance||SurfaceHullClearance(State,Next));
}
// Under the hall's roof there is nowhere to cruise to, only the berth.
bool FHelm104::Indoors104() const
{
    return !State.SceneContext.IsEmpty()&&State.SceneContext==Destination&&!IsSurface(Destination)&&WFHandover104::Inside(State.Position-Port(Destination));
}
FWayfarerFlightSnapshot FHelm104::Level104(float Yaw,float Delta) const
{
    auto Next=State;
    Next.Yaw=MoveAngle(State.Yaw,Yaw,Delta*.65f);Next.Pitch=Move(State.Pitch,0.f,Delta*.45f);Next.Roll=Move(State.Roll,0.f,Delta);
    return Next;
}
void FHelm104::Beat104(float Delta)
{
    Clock+=Delta;
    if(Clock>=5.f&&!SaveFailed&&State.Dock.IsEmpty()){Clock=0;Checkpoint();}
}
void FHelm104::Course104(FVector3f V)
{
    Speed=V.Size();
    if(Speed>1.e-3f)DockMotionDirection=V/Speed;
    else{Speed=0;DockMotionDirection=FVector3f::ZeroVector;}
}
// One step toward the velocity Goal at the drive's limit. False: there is no room even for that.
bool FHelm104::Settle104(FWayfarerFlightSnapshot Next,FVector3f Goal,float Delta)
{
    const FVector3f Now=Velocity104(),Off=Goal-Now;
    const float Needs=Off.Size()/WFHandover104::Drive,Burn=FMath::Min(Needs,Delta);
    const FVector3f After=Needs<=Delta?Goal:Now+Off*(Delta/Needs);
    Next.Position=State.Position+(Now+After)*(.5f*Burn)+After*(Delta-Burn);
    ManualThrottle=0;
    if(!Free104(Next))return false;
    MainDriveOrder=FMath::Clamp(FVector3f::DotProduct(After-Now,Forward())/(WFHandover104::Drive*Delta),0.f,1.f);
    State=Next;Course104(After);
    return true;
}
void FHelm104::Barred104()
{
    const bool Landing=IsSurface(Leg==TEXT("arrive")?Destination:OriginPort);
    Speed=ManualThrottle=0;DockMotionDirection=FVector3f::ZeroVector;Cruise=Docking=false;
    StopReason=Landing?TEXT("surface_blocked"):TEXT("collision_local");
    Notice=Landing?TEXT("起降通道受阻或无法确认净空，已停车；排除后按 C 继续。"):TEXT("防撞系统已停车，按 C 恢复导航。");
}
// What was left of the motion has met the end of free space. The ship stands, the order to fly does not lapse.
void FHelm104::Checked104()
{
    if(Speed>0.f){ManualThrottle=0;Course104(FVector3f::ZeroVector);}else Barred104();
}
// May the leg go on now? If not, this step was spent on turning the present motion into it.
bool FHelm104::Begin104(FVector3f Along,float Length,float Cap,float Accel,float Yaw,float Delta,bool Final)
{
    Cap=FMath::Min(float(PropulsionLimit),Cap);
    const auto Pace=[&](float L){return FMath::Min(Cap,Final?WFHandover104::Berthing(L):WFHandover104::Room(L,Accel));};
    const FVector3f Now=Velocity104();
    const float Toward=FMath::Max(0.f,FVector3f::DotProduct(Now,Along));
    const FVector3f Goal=Along*FMath::Min(Toward,Pace(Length));
    ManualThrottle=0;
    // The leg has its own acceleration. What the drive has left beside it corrects a little in passing.
    if((Goal-Now).Size()<=.5f*(WFHandover104::Drive-Accel)*Delta){Course104(Goal);return true;}
    // Aim at the pace the leg allows where this step ends, or the next one would start too fast again.
    if(!Settle104(Level104(Yaw,Delta),Along*FMath::Min(Toward,Pace(Length-Toward*Delta)),Delta))Checked104();
    return false;
}
// Come to rest where the ship is and stay there.
void FHelm104::Hold104(float Delta)
{
    MainDriveOrder=ManualThrottle=0;
    if(Speed>0.f&&!Settle104(State,FVector3f::ZeroVector,Delta))Course104(FVector3f::ZeroVector);
}
// The same, turning on the spot.
void FHelm104::Face104(float Yaw,float Delta)
{
    if(!Settle104(Level104(Yaw,Delta),FVector3f::ZeroVector,Delta))Checked104();
}
// Straight to Target without pointing the bow there. True once the ship rests on it.
bool FHelm104::Leg104(FVector3f Target,float Yaw,float Cap,float Accel,float Delta)
{
    const FVector3f Way=Target-State.Position;
    const float Length=Way.Size();
    if(Length<=.0005f){Hold104(Delta);return Speed<=0.f;}
    const FVector3f Along=Way/Length;
    Cap=FMath::Min(float(PropulsionLimit),Cap);
    if(!Begin104(Along,Length,Cap,Accel,Yaw,Delta))return false;
    const auto Step=WFPadMotion::segment(Length,Speed,Cap,Accel,Delta);
    const bool There=Step.travel>=Length;
    auto Next=Level104(Yaw,Delta);
    Next.Position=There?Target:State.Position+Along*Step.travel;
    if(!Free104(Next)){Barred104();return false;}
    MainDriveOrder=FMath::Clamp((Step.rate-Speed)*FVector3f::DotProduct(Along,Forward())/(WFHandover104::Drive*Delta),0.f,1.f);
    State=Next;Course104(There?FVector3f::ZeroVector:Along*Step.rate);
    return There;
}
// Back to a point of our own lane without crossing anybody else's: up, across above the
// traffic, and down. From below the lane the same way underneath, a station stands on nothing.
// If that way is barred, the next try takes the other. Inside our own lane go there directly.
void FHelm104::Regain104(FVector3f Fix,bool Direct,float Yaw,float Delta)
{
    const bool Arriving=Leg==TEXT("arrive"),Ground=IsSurface(Arriving?Destination:OriginPort);
    const FVector3f Base=Port(Arriving?Destination:OriginPort),P=State.Position-Base;
    const FVector3f Flat(Fix.X-P.X,0.f,Fix.Z-P.Z);
    const float Side=Flat.Size();
    if(Direct||Side<=.5f)Over104=0;
    else if(!Over104)Over104=Ground||P.Y>=Fix.Y?1:-1;
    const float Level=Fix.Y+WFHandover104::Over*Over104;
    const FVector3f Target=Direct||Side<=.5f?Fix:Side>8.f&&(Level-P.Y)*Over104>.5f?FVector3f(P.X,Level,P.Z):FVector3f(Fix.X,P.Y,Fix.Z);
    const float Length=(Target-P).Size();
    StopReason.Empty();
    if(Ground)SurfacePhase=TEXT("capture");else SurfacePhase.Empty();
    Notice=TEXT("返回航路");
    Leg104(Base+Target,Side>120.f?FMath::Atan2(-Flat.X,-Flat.Z):Yaw,WFHandover104::Reach(Length),Length>60.f?10.f:4.8f,Delta);
    if(!Cruise&&!Ground)Over104=-Over104;
}
// Shared pads: the climb is cleared only above our own. A ship flown away from there goes back first,
// below the approach line (nobody is held up under 78 m) and round the other pad, and asks again.
// Without leave it does not wait at the height of the approach either: both would wait for each other.
bool FHelm104::Column104(float Offset,bool Cleared,float Delta)
{
    const FVector3f Base=Port(OriginPort),P=State.Position-Base;
    const float Row=P.Z-Offset,Side=FMath::Sqrt(P.X*P.X+Row*Row);
    FVector3f To(0.f,P.Y,Offset);
    if(P.Y>=119.98f)return false; // The port frees the pad now.
    if(Side<=1.5f&&(Cleared?SurfacePhase!=TEXT("capture")||Side<=.02f:Side<=.02f&&P.Y<=70.5f))return false;
    if(Side>1.5f&&P.Y>=114.f)To=FVector3f(P.X,120.f,P.Z);
    else{
        const float Level=FMath::Clamp(P.Y,Side>8.f?24.f:-1.f,70.f);
        const float Toward=Row*(Offset>21.f?-1.f:1.f); // How far over on the other pad's side.
        if(FMath::Abs(P.Y-Level)>.5f&&!(Cleared&&Side<=1.5f))To=FVector3f(P.X,Level,P.Z);
        else if(Side>8.f&&Toward>2.f)To=FMath::Abs(P.X)>=40.f?FVector3f(P.X,P.Y,Offset):FVector3f(P.X<0.f?-44.f:44.f,P.Y,P.Z);
    }
    const float Length=(To-P).Size();
    StopReason.Empty();SurfacePhase=TEXT("capture");Notice=TEXT("返回航路");
    Leg104(Base+To,0.f,WFHandover104::Reach(Length),Length>60.f?10.f:4.8f,Delta);
    return true;
}
// The way home from here. -1: this step brought the ship back toward its own lane.
// A ship already partly inside can finish clearing the doorway.
int32 FHelm104::Lane104(FVector3f P,FString& Label,bool BoardingStowed,float Delta)
{
    using namespace WFHandover104;
    FVector3f Fix(0.f,0.f,-300.f);
    WFLane::HomeRow104(Fix);
    const int32 Right=WFLane::Permit104(Label);
    if(!BoardingStowed)return Right;
    if(Right==2&&Basin(P)&&FMath::Abs(P.Z)>=Sill&&WFLane::Renew369()){
        Label=TEXT("等待续签进港许可");return 0;
    }
    if((Right==2&&Basin(P))||Enters104(P)){
        Yield104=false;
        // The docking pilot can start anywhere in the basin.
        if(Cruise&&!Faces(P,true)){Cruise=false;Docking=true;}
        return 2;
    }
    // A merge behind the ship ahead is not the right to dock.
    if(Docking){Docking=false;Cruise=true;Leg=TEXT("arrive");}
    const bool Track=OnRow(P,Fix)||OnLine(P,Fix),Lapsed=WFLane::Lapsed104();
    // Someone else is first: standing in the lane would hold up both. Or the line has been dead for so
    // long that the port no longer counts us in, and sends the next ship straight through here.
    if(Track||Lapsed)Yield104=Right==0&&(Yield104||Lapsed||WFLane::Queue104()>0);
    if((P-Fix).SizeSquared()<=.25f)Yield104=false;
    if(Track&&!Yield104)return Right;
    if(!Yield104&&Ahead(P)&&P.Z>=Fix.Z-2.f){
        // Still between our own edges: the nearest free point of the line will do.
        Regain104(FVector3f(0.f,Fix.Y,FMath::Clamp(P.Z,Fix.Z,-226.f)),true,UE_PI,Delta);
    }else Regain104(Fix,OnRow(P,Fix)||Beside(P,Fix),UE_PI,Delta);
    return -1;
}
// The ordinary pilot steers straight at its next point. From beside the lane that is
// either not admitted by the long route or leads through a wall.
bool FHelm104::Recover104(float Delta)
{
    using namespace WFHandover104;
    if(State.SceneContext.IsEmpty())return false;
    if((Leg==TEXT("depart")||Leg==TEXT("transit"))&&State.SceneContext==OriginPort&&!IsSurface(OriginPort)){
        const FVector3f Q=State.Position-Port(OriginPort);
        // Out here the long route can begin anywhere, a jump to another system only inside its gate.
        const bool Far=Q.Size()>=350.f;
        if((Far&&WFInterstellar::SystemForPort(OriginPort)==WFInterstellar::SystemForPort(Destination))||
           (FMath::Abs(Q.X)<=4.5f&&FMath::Abs(Q.Y)<=1.5f&&Q.Z<=55.f))return false;
        const FVector3f Out(0.f,0.f,FMath::Clamp(Q.Z,-320.f,-90.f));
        if(Inside(Q))Leg104(Port(OriginPort)+FVector3f(0.f,0.f,Q.Z),0.f,5.f,2.5f,Delta);
        else if(!Far&&(Ahead(Q)||(FMath::Abs(Q.X)<17.f&&FMath::Abs(Q.Y)<15.f&&Q.Z<0.f)))Leg104(Port(OriginPort)+Out,0.f,13.f,4.8f,Delta);
        else Regain104(FVector3f(0.f,0.f,FMath::Min(Out.Z,-150.f)),Far&&Ahead(Q),0.f,Delta);
        return true;
    }
    if(Leg==TEXT("arrive")&&State.SceneContext==Destination&&!IsSurface(Destination)){
        const FVector3f P=State.Position-Port(Destination);
        const bool Home=Destination==TEXT("haven");
        if(Faces(P,Home))return false;
        const float Side=!Home&&P.Z>0.f?1.f:-1.f;
        if(Ahead(FVector3f(P.X,P.Y,-FMath::Abs(P.Z)))&&P.Z*Side>0.f)
            Leg104(Port(Destination)+FVector3f(0.f,0.f,Side*FMath::Max(FMath::Abs(P.Z),100.f)),Side<0.f?UE_PI:0.f,13.f,4.8f,Delta);
        else Regain104(FVector3f(0.f,0.f,300.f*Side),false,Side<0.f?UE_PI:0.f,Delta);
        return true;
    }
    return false;
}
// A vessel partly inside owns the doorway under the harbour grace period.
// Stopping distance by itself is never the right to cross from outside.
bool FHelm104::Enters104(FVector3f P) const
{
    if(WFHandover104::Inside(P))return true;
    return FMath::Abs(P.Z)<WFHandover104::Sill&&FMath::Abs(P.X)<=17.f&&
           P.Y>=-2.3f&&P.Y<=15.f&&WFLane::Reserved104();
}
// By hand the doorway stays shut without a valid permit. Only the motion into it is taken
// away, every other direction is the pilot's. A ship too fast to stop brakes all the way.
FVector3f FHelm104::Doorstep104(FVector3f Before,FVector3f Step,float Delta)
{
    if(Destination!=TEXT("haven")||State.SceneContext!=Destination)return Step;
    const FVector3f P=State.Position-Port(Destination),Way=Step/Delta;
    const float Side=P.Z<0.f?1.f:-1.f,In=Way.Z*Side,Ahead=FMath::Max(0.f,FMath::Abs(P.Z)-WFHandover104::Sill);
    const auto Mouth=[](FVector3f Q){return FMath::Abs(Q.X)<=34.f&&FMath::Abs(Q.Y)<=36.f;};
    FString Label;
    const bool Cleared=WFLane::Permit104(Label)==2;
    if((Cleared&&!WFLane::Renew369())||Enters104(P)||Ahead>1200.f||(!Mouth(P+Step)&&!(In>.1f&&Mouth(P+Way*(Ahead/In))))){
        if(Waits104){Waits104=false;Notice.Reset();}
        return Step;
    }
    // A little under the drive's limit, so that the drive can always follow.
    // Bound the step too. A frame hitch or a fast approach may leave less than
    // one normal braking step. Preserve motion parallel to the entrance.
    const float Room=FMath::Max(0.f,Ahead-.05f);
    const float Brake=FMath::Max(FMath::Sqrt(2.f*16.f*Room),Before.Z*Side-WFHandover104::Drive*Delta);
    const float Most=FMath::Min(Brake,Room/Delta);
    if(In<=Most)return Step;
    FVector3f Main=Velocity104();
    if(Main.Z*Side>Most){Main.Z=Most*Side;Course104(Main);}
    ManualThrottle=FMath::Min(ManualThrottle,Speed);
    Step.Z=Most*Side*Delta;
    Waits104=true;Notice=Cleared?FString(TEXT("等待续签进港许可")):Label;
    return Step;
}
