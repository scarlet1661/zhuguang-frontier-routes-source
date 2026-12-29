"""T0024: what stands in the hold and what is built in count for every stop, not only for speeding up by hand.
One figure (Flight.ManualImpulse) and one formula for the ship's screen, the closed doorway and the automatic pilot.
An empty ship without an outfit flies as before, frame by frame, but for three things: the hint to brake comes earlier,
X on the way out still holds beyond 350 m, and by hand from the route the port's space begins up to 55 m sooner.
Nothing new is saved."""
def install(change,read,unit):
    drive='WFHandover104::Drive'
    helper='namespace\n{\nfloat Move(float Value,float Goal,float Step)'
    pilot='// One ship per process has a pilot. Another flight begins with a clean record.'
    change("Flight.cpp",
        (helper,unit("brake112_drive.inl")+helper),
        (pilot,unit("brake112_hint.inl")+"\n"+pilot),
        # the two last legs into a berth
        ('float FreightTravel(float Distance,float Delta,float Limit,float& Speed)','float FreightTravel(float Distance,float Delta,float Limit,float& Speed,double Weak)'),
        ('    constexpr double A=5.75, B=4.25, Tail=10., Enter=5.;','    const double A=5.75*Weak, B=4.25*Weak;\n    constexpr double Tail=10., Enter=5.;'),
        ('float DockTravel(float Distance,float Delta,float Limit,float& Speed)','float DockTravel(float Distance,float Delta,float Limit,float& Speed,double Weak)'),
        ('    constexpr double A=8.; // m/s²; at 24 m/s braking starts 36 m out.','    const double A=8.*Weak; // m/s²; at 24 m/s braking starts 36 m out, sooner with a load.'),
        ('FinalDock?17.5f:24.f,FinalDock?5.75f:8.f,State.Yaw,Delta,FinalDock)','FinalDock?17.5f:24.f,(FinalDock?5.75f:8.f)*WFDrive112::Weak(*this),State.Yaw,Delta,FinalDock)'),
        ('FreightTravel(Length,Delta,PropulsionLimit,NextSpeed)','FreightTravel(Length,Delta,PropulsionLimit,NextSpeed,WFDrive112::Weak(*this))'),
        ('DockTravel(Length,Delta,PropulsionLimit,NextSpeed);','DockTravel(Length,Delta,PropulsionLimit,NextSpeed,WFDrive112::Weak(*this));'),
        ('Forward())/(8.f*Delta),0.f,1.f);','Forward())/(8.f*WFDrive112::Weak(*this)*Delta),0.f,1.f);'),
        # the main drive, by hand and in the open
        ('    const float Acceleration=Departure287?','    // By hand the ship brakes as well as it speeds up. It used to brake at 20 m/s2, whatever it carried.\n    const bool Hand112=!Cruise&&!Docking&&State.Dock.IsEmpty();\n    const float Acceleration=(Departure287?'),
        ('        (!Cruise&&!Docking&&State.Dock.IsEmpty()&&Throttle>Speed?20.f*ManualImpulse:20.f);','        WFDrive112::Full)*(Hand112?ManualImpulse:WFDrive112::Weak(*this));'),
        # 556 is what the next leg can take from here: 2 x 8 m/s2 x 34.75 m. A heavier ship comes in that much slower.
        ('Sqrt((Length-125.f)*5.1f+556.f));','Sqrt(((Length-125.f)*5.1f+556.f)*WFDrive112::Weak(*this)));'),
        ('(Leg==TEXT("arrive")?125:15))*20));','(Leg==TEXT("arrive")?125:15))*20*WFDrive112::Weak(*this)));'),
        ('Helm104.Ease104+='+drive+'*Delta;','Helm104.Ease104+=WFDrive112::Own(*this)*Delta;'),
        ('Forward())/(20.f*Delta),0.f,1.f);','Forward())/((Hand104?WFDrive112::Own(*this):WFDrive112::Full*WFDrive112::Weak(*this))*Delta),0.f,1.f);'),
        # the legs of the automatic pilot
        ('static float Reach(float Length){return Length<=60.f?13.f:FMath::Min(160.f,FMath::Sqrt(169.f+20.f*(Length-60.f)));}',
         'static float Reach(float Length,float Weak){return Length<=60.f?13.f:FMath::Min(160.f,FMath::Sqrt(169.f+20.f*Weak*(Length-60.f)));}'),
        ('static float Berthing(float Length){return Length>10.f?FMath::Sqrt(25.f+8.5f*(Length-10.f)):','static float Berthing(float Length,float Weak){return Length>10.f?FMath::Sqrt(25.f+8.5f*Weak*(Length-10.f)):'),
        ('    const float Needs=Off.Size()/'+drive+',Burn=','    const float Drive112='+drive+'*WFDrive112::Weak(F),Needs=Off.Size()/Drive112,Burn='),
        ('Forward())/('+drive+'*Delta),0.f,1.f);\n    State=Next;Course104(After);','Forward())/(Drive112*Delta),0.f,1.f);\n    State=Next;Course104(After);'),
        ('    const auto Pace=[&](float L){return FMath::Min(Cap,Final?WFHandover104::Berthing(L):','    const float Weak112=WFDrive112::Weak(F);\n    const auto Pace=[&](float L){return FMath::Min(Cap,Final?WFHandover104::Berthing(L,Weak112):'),
        ('.5f*('+drive+'-Accel)*Delta)','.5f*('+drive+'*Weak112-Accel)*Delta)'),
        ('    const FVector3f Way=Target-State.Position;\n    const float Length=Way.Size();\n    if(Length<=.0005f)','    Accel*=WFDrive112::Weak(F);\n    const FVector3f Way=Target-State.Position;\n    const float Length=Way.Size();\n    if(Length<=.0005f)'),
        ('DotProduct(Along,Forward())/('+drive+'*Delta),0.f,1.f);','DotProduct(Along,Forward())/('+drive+'*WFDrive112::Weak(F)*Delta),0.f,1.f);'),
        ('FMath::Atan2(-Flat.X,-Flat.Z):Yaw,WFHandover104::Reach(Length),','FMath::Atan2(-Flat.X,-Flat.Z):Yaw,WFHandover104::Reach(Length,WFDrive112::Weak(F)),'),
        ('Leg104(Base+To,0.f,WFHandover104::Reach(Length),','Leg104(Base+To,0.f,WFHandover104::Reach(Length,WFDrive112::Weak(F)),'),
        ('            const float cap=FMath::Min(float(PropulsionLimit),cross?13.f:32.f);','            const float cap=FMath::Min(float(PropulsionLimit),cross?13.f:32.f),pull=(cross?4.8f:4.25f)*WFDrive112::Weak(*this);'),
        ('Begin104(D/Length,Length,cap,cross?4.8f:4.25f,UE_PI,Delta)','Begin104(D/Length,Length,cap,pull,UE_PI,Delta)'),
        ('segment(Length,Speed,cap,cross?4.8f:4.25f,Delta);','segment(Length,Speed,cap,pull,Delta);'),
        # the doorway at Haven without a permit
        ('    FString Label;\n    const bool Cleared=WFLane::Permit104(Label)==2;\n    if(In<-.01f','    FString Label;\n    const float Own112=WFDrive112::Own(F);\n    const bool Cleared=WFLane::Permit104(Label)==2;\n    if(In<-.01f'),
        ('Enters104(P)||Ahead>1200.f||','Enters104(P)||Ahead>1200.f/WFDrive112::Weak(F)||'),
        ('Sqrt(2.f*16.f*Room),Before.Z*Side-'+drive+'*Delta);','Sqrt(2.f*WFDrive112::Share*Own112*Room),Before.Z*Side-Own112*Delta);'),
        # the surface ports. The low curve is flown on a slower clock, so that its bends ask less.
        ('    const bool Curved=Low&&Next.Valid&&Curve(Delta);','    const float Weak112=WFDrive112::Weak(*this),Clock112=FMath::Sqrt(Weak112);\n    const bool Curved=Low&&Next.Valid&&Curve(Delta*Clock112);'),
        ('Speed<=Full+.5f*'+drive+'*Delta)','Speed<=Full+.5f*'+drive+'*Weak112*Delta)'),
        ('FMath::Min(Full,Speed+10.f*Delta);','FMath::Min(Full,Speed+10.f*Weak112*Delta);'),
        ('1.02f*'+drive+'*Delta)','1.02f*'+drive+'*Weak112*Delta)'),
        ('if(Pace<Full)Curve(Delta*Pace/Full);','if(Pace<Full)Curve(Delta*Clock112*Pace/Full);'),
        ('            Cap=FMath::Min(float(PropulsionLimit),Cap);\n            if(Length>0.f&&!Helm104.Begin104','            Cap=FMath::Min(float(PropulsionLimit),Cap);Accel*=Weak112;\n            if(Length>0.f&&!Helm104.Begin104'),
        ('(FMath::Square(Next.Speed)/(2.f*'+drive+')+','(WFDrive112::Metres(Next.Speed,'+drive+'*Weak112)+'))
    grade='static bool Follow104(FWayfarerGameplay& G,FHelm104 Helm104,WFTransit::FState& Preview,'
    change("Gameplay.cpp",
        (grade,unit("brake112_grade.inl")+grade),
        ('        float(180.*FMath::Lerp(2./3.,1.,Health)));\n','        float(180.*FMath::Lerp(2./3.,1.,Health)));\n    Flight.ManualImpulse=WFDrive112::Grade(*this);\n'),
        ('    Flight.ManualImpulse=WFEconomy::Impulse(M(Session.Data(),"economy"));\n',''),
        # X on the way out used to be forgotten at the port's border: the route went on at the speed of that moment
        ('    const bool ManualExit=!Flight.Cruise&&Local.Size()>=350&&','    // A ship on its way to rest stands first. The route knows nothing of an X that was pressed in here.\n    const bool Stops112=Flight.ManualThrottle<=0.f&&Flight.Speed>0.f;\n    const bool ManualExit=!Flight.Cruise&&!Stops112&&Local.Size()>=350&&'))
    change("GameplayStellar.cpp",
        ('static int32 Arrive104(','namespace WFDrive112 {double Warn(const FWayfarerFlight&,double);}\nstatic int32 Arrive104('),
        ('    // A fast ship comes earlier: in front of the doorway the rule needs the whole braking distance.\n','    // A fast ship comes earlier: in front of the doorway the rule needs the whole braking distance,\n    // and the pilot a second to read the hint, which only the port\'s own space gives.\n'),
        ('Inward*Inward<28.*FMath::Max(0.,FMath::Abs(At.Z)-72.)','WFDrive112::Warn(G.Flight,Inward)<FMath::Max(0.,FMath::Abs(At.Z)-72.)'))
    # The cold-chain page flies the station trip in advance. A loaded ship takes a little longer now.
    page='namespace ZGChill355 {\nusing namespace WFData;\nstruct FClock {'
    change("ClientHUD.cpp",
        (page,'namespace WFDrive112 {float Grade(const WFData::Map&,int32);}\n'+page.replace('struct','// Inspect weighs the lot, Schedule flies with it. The page asks them in this order.\nstatic float Drive112=1.f;\nstruct')),
        ('        plane.PropulsionLimit=SpeedLimit;\n','        plane.PropulsionLimit=SpeedLimit;plane.ManualImpulse=Drive112;\n'),
        ('    lot.Space=BaseSpace(economy);\n','    lot.Space=BaseSpace(economy);Drive112=WFDrive112::Grade(economy,lot.Other+lot.Qty);\n'))
    read_out='FString WFApproach::FSample::CrossTrackText() const'
    change("ApproachFeedback.cpp",
        (read_out,'namespace WFDrive112 {double Stop(const FWayfarerFlight&,double);double Warn(const FWayfarerFlight&,double);double Shut(const FWayfarerFlight&);}\n'+read_out),
        ('    // Flight.Tick brakes the forward axis at 20 m/s^2. This continuous estimate\n','    // Flight.Tick brakes the forward axis with what this ship has for its load. This continuous estimate\n'),
        ('    R.BrakeMetres=R.ForwardSpeed*R.ForwardSpeed/40.;\n','''    R.BrakeMetres=WFDrive112::Stop(F,R.ForwardSpeed);
    // On the way out nobody has to stand at the guide point. Everywhere else the hint comes while
    // there is still time for it, and a doorway that is shut to us comes before the berth.
    const bool Leaves=Guide.Kind==TEXT("exit")||Guide.Kind==TEXT("climb");
    const double Due112=Leaves?R.BrakeMetres:WFDrive112::Warn(F,R.ForwardSpeed);
'''),
        ('FMath::Cos(FMath::DegreesToRadians(Guide.RightDegrees))*FMath::Cos(FMath::DegreesToRadians(Guide.UpDegrees))>.5&&R.BrakeMetres>=Guide.Distance)',
         '((FMath::Cos(FMath::DegreesToRadians(Guide.RightDegrees))*FMath::Cos(FMath::DegreesToRadians(Guide.UpDegrees))>.5&&Due112>=Guide.Distance)||Due112>=WFDrive112::Shut(F)))'))
