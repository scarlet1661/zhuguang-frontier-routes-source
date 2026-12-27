    // Beside a cabinet, retreat along its face. A clear centre aisle does
    // not let the pilot work through a robot parked in front of the switches.
    const bool Service358=RobotGround&&!CabinConfigured&&Target==TEXT("engineering")&&
        FVector::DistSquared2D(WorkPoint,FVector(-813.482,141.669,0))<49.&&
        FVector::DistSquared2D(Feet(),WorkPoint)<116.*116.;
    const bool Needs358=Service358&&FVector::DistSquared2D(Player,WorkPoint)<150.*150.;
    if(FMath::Abs(Delta.Z)>120||(!Needs358&&Delta.SizeSquared2D()>150*150)){EndYield();return;}
    if(RobotGround&&!Yielding){
        Yielding=true;Blocked=true;WorkClock=0;YieldClock=.32;
        Route.Empty();PlannedTarget.Empty();return;
    }
    if(Needs358){
        Blocked=true;WorkClock=0;
        if(!Route.IsEmpty()){
            // Stop if the pilot changes sides or walks into our selected exit.
            const FVector Step358=Route[0]-GetActorLocation();
            if(Step358.X*Delta.X+Step358.Y*Delta.Y<-.01||
               !Clear(GetActorLocation(),Route[0],false)){
                Route.Empty();YieldClock=.32;return;
            }
            AdvanceWalk(Dt);Blocked=true;return;
        }
        if(FMath::Abs(Feet().X-WorkPoint.X)>68.&&Delta.SizeSquared2D()>74.*74.)return;
        YieldClock-=Dt;
        if(YieldClock>0.)return;
        YieldClock=.55;
        const FVector Side358(.99518472,.09801647,0.);
        const FVector Out358(.09801647,-.99518472,0.);
        const double Sign358=Delta.X>0.?1.:-1.;
        for(double Dx358:{84.,76.,96.,64.,48.,32.}){
            for(double SignChoice358:{Sign358,-Sign358}){
                for(double Dy358:{0.,8.,18.,27.}){
                    const FVector Berth358=WorkPoint+Side358*(Dx358*SignChoice358)+Out358*Dy358;
                    const FVector D358=Berth358-Feet();
                    if(D358.X*Delta.X+D358.Y*Delta.Y<0.||FMath::Abs(Berth358.X-WorkPoint.X)<FMath::Abs(Feet().X-WorkPoint.X)+5.)continue;
                    FVector Place358;
                    if(!Supported(Berth358,Place358,false)||!Clear(GetActorLocation(),Place358,false)||
                       !RobotRouteSupported(GetActorLocation(),Place358))continue;
                    Goal=Place358;Route.Add(Place358);return;
                }
            }
        }
        // Nobody is moved or clipped through a fixture when both sides are occupied.
        RobotBlockReason=TEXT("柜侧没有安全退路");return;
    }