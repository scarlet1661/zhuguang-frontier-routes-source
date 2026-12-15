"""C03 remains on its own sampled rig. The K01 scale, screen and lift share one pose."""
def apply(read,write,unit,patch,version):
    f='WayfarerCargo.h'
    cue='bool TakingUp() const;'
    write(f,patch(read(f),cue,cue+'\n    bool AtRackForks() const;'))
    f='WayfarerCargo.cpp'
    s=read(f)
    cue='bool FWayfarerCargo::TakingUp() const{'
    s=patch(s,cue,'namespace {\n'+unit('carrier_motion.inl')+'''\n}
bool FWayfarerCargo::AtRackForks() const{
    return HasReceivingDock() && HasCarrier() && CarrierVisible && RoverVisible &&
           IsScalePickup(RoverPosition.X,FaceRow,ReceiveYaw,CarrierPosition.Z-RoverPosition.Z);
}
'''+cue)
    # Body and deck remain in the same parameter, even when the clock goes
    # backwards during discharge. Seek still uses the unmodified phase time.
    a='if(CustomRig)return CargoMetres(Sample(T).CaseCm);'
    s=patch(s,a,a+'\n    if(HasReceivingDock())T=DockDrive(T);')
    a='GroundFlap=K.GroundFlap;return;}LiftHeight='
    s=patch(s,a,'GroundFlap=K.GroundFlap;return;}\n    if(HasReceivingDock())T=DockDrive(T);\n    LiftHeight=')
    a='return MoveVector(Base(ReturnTime(Clock)),ReturnTail,Tail*2.5f);'
    s=patch(s,a,'''const auto From=Base(ReturnTime(Clock));
    if(Tail>0 && HasReceivingDock()){
        const float Remaining=FVector3f::Distance(From,ReturnTail);
        if(Remaining<=Tail*2.5f)return ReturnTail;
        return FMath::Lerp(From,ReturnTail,DockStroke(Tail*2.5f/Remaining,.24f));
    }
    return MoveVector(From,ReturnTail,Tail*2.5f);''')
    write(f,s)
    f='WayfarerHoldPlan298.h'
    s=read(f)
    s=patch(s,'const float Reach=Pos>21.f?FMath::Clamp(-Cargo.CarrierPosition.Z*12.5f',
              'const float Reach=Cargo.AtRackForks()?FMath::Clamp((Cargo.RoverPosition.Z-Cargo.CarrierPosition.Z)*12.5f')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    a=s.index('static bool OnRackForks(');b=s.index('static FString TruckStatus(',a)
    s=patch(s,s[a:b],'')
    s=patch(s,'if(OnRackForks(C))return TEXT("从货架托起");','if(C.AtRackForks())return TEXT("托起货盘");')
    s=patch(s,'if(FMath::Abs(C.ReceiveYaw)>87.f && C.RoverPosition.X>21.f)return TEXT("放入库位");',
              'if(C.AtRackForks())return TEXT("放入库位");')
    # New labels are tied to truck motion, not the location of the warehouse camera.
    s=patch(s,'if(C.RoverPosition.X>20.f)return TEXT("驶出仓库");',
              'if(C.LoadingHere()&&C.RoverPosition.X>=FWayfarerCargo::FaceRow-.04f)return TEXT("转向货梯");\n    if(C.RoverPosition.X>20.f)return TEXT("驶出仓库");')
    write(f,s)
