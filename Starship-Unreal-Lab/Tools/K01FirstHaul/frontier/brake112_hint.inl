// ZG-DESK-112. What the pilot is told, with the same drive and the same reserve as the doorway
// below: where the hint comes up there is a second left for X before the ship slows down by itself.
namespace WFDrive112 {
double Stop(const FWayfarerFlight& F,double Speed){return Metres(Speed,double(Own(F)));}
double Warn(const FWayfarerFlight& F,double Speed){return Stop(F,Speed)/Share+Speed;}
// Straight on to the doorway at Haven while it is shut to us. Anywhere else there is no such line.
double Shut(const FWayfarerFlight& F)
{
    if(F.Destination!=TEXT("haven")||F.State.SceneContext!=F.Destination)return UE_BIG_NUMBER;
    const FVector3f P=F.State.Position-FWayfarerFlight::Port(F.Destination),Way=F.Forward();
    const float In=Way.Z*(P.Z<0.f?1.f:-1.f),Ahead=FMath::Abs(P.Z)-WFHandover104::Sill;
    if(Ahead<=0.f||In<=.1f)return UE_BIG_NUMBER;
    const FVector3f Door=P+Way*(Ahead/In);
    FString Label;
    return FMath::Abs(Door.X)<=34.f&&FMath::Abs(Door.Y)<=36.f&&WFLane::Permit104(Label)!=2?double(Ahead/In):UE_BIG_NUMBER;
}
}