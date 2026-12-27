// The service arm belongs to the base. Roll only on the measured wheel headings,
// pivot with independent steering, and never turn with a tool out of its cradle.
namespace {
bool TurnBase356(AWayfarerEngineerPawn& Worker,const WFRobotGround::FSurface* Ground,
                 double (&Steering)[4],double TargetYaw,float Dt){
    const double Yaw=Worker.GetActorRotation().Yaw;
    const double Turn=FMath::FindDeltaAngleDegrees(Yaw,TargetYaw);
    if(FMath::Abs(Turn)<.01)return true;
    if(!Ground||!Worker.RobotPose().CanMove||Worker.WorkPose().Active)return false;
    const double Next=Yaw+FMath::Clamp(Turn,-90.*Dt,90.*Dt);
    double Steer[4],Distance[4]={};
    for(int I=0;I<4;++I)Steer[I]=Steering[I];
    const auto Feet=Worker.Feet();
    WFRobot::MeasureWheels(Feet,Yaw,Feet,Next,Steer,Distance);
    WFRobotGround::FSolution Support;
    if(!Ground->Solve(Feet,Next,Support,Steer)){
        Worker.Blocked=true;
        Worker.RobotBlockReason=TEXT("转向时轮下无支承");
        return false;
    }
    for(int I=0;I<4;++I)Steering[I]=Steer[I];
    Worker.SetActorRotation(FRotator(0,Next,0));
    return false;
}
}