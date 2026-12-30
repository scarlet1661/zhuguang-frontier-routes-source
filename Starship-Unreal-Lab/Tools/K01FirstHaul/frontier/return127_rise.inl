// An older version could leave a ship under the land round a port. Its way back starts straight up, and the land collides from
// below as well. Such a ship, with a part of its hull under the land when the way or the stop before it began, may rise
// through it. No other may. Low and High are the corners of the hull, in metres: ahead, right, up.
namespace WFSmoothFlight {
bool Rising127(const WFTransit::FState& From,const WFTransit::FState& To,FVector3d Low,FVector3d High){
    const auto* C=To.Smooth.Get();
    if(!From.Smooth||!C||!(C->Mode==EMode::Rejoin?C->StartRate>1:C->Mode==EMode::BrakeManual&&C->TargetAuto)||Above127(From.Smooth->Position)>=40)return false;
    const auto Right=C->StartForward.Cross(C->StartUp);
    for(int32 I=0;I<2;++I){
        const auto& Port=WFStellar::Find(I?TEXT("mine_surface"):TEXT("agri_surface"))->Frame;
        if((C->Position-From.Smooth->Position).Dot(Port.Up)<0)continue;
        for(int32 K=0;K<70;++K){ // Seven along, five across, on the bottom and on the top.
            const auto At=Port.ToLocal(C->StartPosition+C->StartForward*(Low.X+(High.X-Low.X)*(K%7)/6.)+Right*(Low.Y+(High.Y-Low.Y)*(K/7%5)/4.)+C->StartUp*(K<35?Low.Z:High.Z));
            if(FMath::Abs(At.Y)<3000.&&FMath::Max(FMath::Abs(At.X),FMath::Abs(At.Z))<11200.&&At.Y<WFLand127::Top(I==1,-At.Z,At.X,0.))return true;
        }
    }
    return false;
}
}
