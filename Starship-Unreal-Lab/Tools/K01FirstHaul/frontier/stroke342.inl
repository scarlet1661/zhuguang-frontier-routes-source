    // Check a proposed stroke without moving actors, advancing traction or
    // mutating ownership. Test the previously denied stride too, even at a
    // higher frame rate. A clear frame spends only its own delta.
    using EHold342=EYield342;
    const auto Blocked342=[&](float Step)->EHold342{
        const WFGuard342::Person Body{*Crew};
        const bool Empty=Approaching||Returning;
        const float Clock=ReturnClock+Step;
        const float T=Empty?ReturnTime(Clock):Gripping?TripEnd():
            Outbound?FMath::Max(ReceiptTime(),TripEnd()-Elapsed-Step):
            FMath::Min(TripEnd(),Elapsed-PrepSeconds()+Step);
        const WFGuard342::Drive Motion(HasReceivingDock()?DockDrive(T):T);
        if(Body.Lift(LiftHeight,Motion.Lift))return EHold342::Lift;
        if(Body.Gate(GateHeight,Motion.Gate))return EHold342::Gate;
        const auto Cart=Empty?ReturnPosition(Clock):Base(T);
        const auto Point=Empty?(Returning&&Clock<.55f?At(ReturnStart):Cart+FVector3f(0,.02f,0)):At(T);
        const bool Picking=LoadingHere()&&!Empty&&T<-2.f;
        const float Extension=Approaching?0.f:Returning?1.f-Clamp(Clock/.55f):
            Gripping?Clamp(Clock/.65f):Picking?Smooth((T+2.74f)/.74f):1.f;
        const auto To=WFGuard342::Tip(Cart,Picking&&T<-2.72f?Cart:Point,Extension);
        const auto From=HasRoverPose&&!NewCycle342?
            WFGuard342::Tip(RoverPosition,ToolTarget,Retract):RoverPosition;
        if(!Empty&&!Gripping&&Body.Load(CarrierPosition,Point))return EHold342::Tray;
        if(Body.Cart(RoverPosition,Cart))return EHold342::Cart;
        if(Body.Arm(RoverPosition,From)||Body.Arm(From,To)||Body.Arm(Cart,To))return EHold342::Fork;
        return EHold342::Clear;
    };
    if(!CustomRig&&Crew){
        Halt342=Blocked342(Dt);
        if(Halt342==EHold342::Clear&&SweepTime342>Dt)Halt342=Blocked342(SweepTime342);
        if(Halt342!=EHold342::Clear){
            SweepTime342=FMath::Max(SweepTime342,Dt);
            Waiting=true;
        }
    }
    if(!Waiting)SweepTime342=0.f;
