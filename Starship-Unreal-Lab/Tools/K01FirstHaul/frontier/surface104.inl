    // ZG-DESK-104. The same legs and the same low final as before. New: each of them takes over the
    // velocity the ship has, and leave is asked for at the point where the ship could still stop.
    const auto& Landing=Surfaces[LandingPort];
    const bool Ridge=LandingPort==TEXT("mine_surface"),Low=Arriving&&(Ridge||LandingPort==TEXT("agri_surface"));
    const FVector3f Local=State.Position-Port(LandingPort),Relative=State.Position-Berth,Gate=WFSurface::Gate(Landing,Berth);
    const bool Shelf=Arriving&&Ridge&&WFLane::OnShelf273(Local);
    if(Arriving&&!Shelf&&!WFSurface::InFunnel(Landing,Berth,State.Position)){
        // Beside the approach: to our own waiting point, or to the gate where nobody queues.
        if(!Filed104)Row104=Gate-Port(LandingPort);
        Helm104.Regain104(Row104,Filed104&&WFHandover104::OnRow(Local,Row104),0.f,Delta);
        return true;
    }
    if(Arriving&&Relative.Y<=3.f&&FMath::Max3(FMath::Abs(AngleDelta(State.Yaw,0.f)),FMath::Abs(State.Pitch),FMath::Abs(State.Roll))>.01f){
        // Never touch down askew after a turn by hand just above the pad.
        Helm104.Face104(0.f,Delta);
        if(Cruise)SurfacePhase=TEXT("descend");
        return true;
    }
    auto Next=WFSurface::Step(Landing,Berth,State.Position,Departing,Delta,PropulsionLimit);
    auto Proposed=Helm104.Level104(0.f,Delta);
    FVector3f Along=FVector3f::ZeroVector;
    // In the shared sector the last 42 m are flown straight down.
    const float Drop=Ridge&&WFLane::Vertical274()?42.f:0.f;
    WFLowFinal::Solution Guide;
    const auto Curve=[&](float Seconds){
        return WFLowFinal::next(Relative.X,Relative.Y,Relative.Z,Landing.Height,Landing.GateDistance,Landing.DescentSpeed,
            PropulsionLimit,Landing.AlignSpeed,Seconds,Guide,Drop);
    };
    const bool Curved=Low&&Next.Valid&&Curve(Delta);
    FVector3f Way=Berth+FVector3f(0.f,Guide.Above,Guide.Along)-State.Position;
    const float Full=FMath::Max(Way.Size()/Delta,1.e-6f);
    // Straight above the pad both ways down are the same line: do not brake for the slower one there.
    if(Curved&&(Relative.Y>Drop||Speed<=Full+.5f*WFHandover104::Drive*Delta)){
        const FVector3f Now=Helm104.Velocity104(),Down=Way/(Full*Delta);
        Next.Phase=Guide.Above<=14.f?TEXT("descend"):TEXT("align");
        // The curve carries its own pace and has no memory of a stop. It bends and slows by up to
        // 18.5 m/s2. Join it at the speed the ship has, then build its pace up again.
        const float Pace=FMath::Min(Full,Speed+10.f*Delta);
        if((Down*Pace-Now).Size()>1.02f*WFHandover104::Drive*Delta){
            if(!Helm104.Settle104(Helm104.Level104(0.f,Delta),Down*FMath::Clamp(FVector3f::DotProduct(Now,Down),0.f,Full),Delta))Helm104.Checked104();
            if(Cruise)SurfacePhase=Next.Phase;
            return true;
        }
        if(Pace<Full)Curve(Delta*Pace/Full);
        Next.Position=Berth+FVector3f(0.f,Guide.Above,Guide.Along);
        Next.Complete=Next.Position==Berth;
        Way=Next.Position-State.Position;
        Next.Speed=Way.Size()/Delta;
        if(Next.Speed>0.f)Along=Way/(Next.Speed*Delta);
        Proposed.Pitch=Move(State.Pitch,Guide.Pitch,Delta*.16f);
    }else{
        FVector3f Target=Berth;
        FString Phase=Next.Phase;
        float Cap=Landing.AlignSpeed,Accel=5.f;
        bool Ends=false;
        if(Shelf&&(FMath::Abs(Relative.X)>.001f||Relative.Z>Landing.GateDistance)){
            // First turn onto the axis in our own row, then follow it. Do not
            // cut across a closer holding fix on a diagonal toward the runway.
            const bool Lateral=FMath::Abs(Relative.X)>.001f;
            Target=Lateral?FVector3f(Berth.X,State.Position.Y,State.Position.Z):Gate;
            if(Lateral){Cap=13.f;Accel=4.8f;}
            Phase=TEXT("capture");Next.Valid=true;
        }else if(Departing){
            // Explicit v9 pilot takeover can leave the old narrow departure segment. Recover by a
            // swept vertical climb, then across to the nearest point of the way out.
            // Legacy restored positions retain their original strict rejection rules.
            const bool Astray=!Next.Valid&&State.SceneContext==OriginPort&&Relative.Y>=0.f&&Relative.Size()<18000.f;
            // WFSurface recognises either segment in the last 20 mm.
            // Stellar admission is stricter (10 mm). Continue on the actual lift
            // axis through the overlap, even if the pad lease was just returned.
            const bool Crown=Relative.Y>=Landing.Height-.021f&&Relative.Y<Landing.Height&&
                             (SurfacePhase==TEXT("climb")||FMath::Abs(Relative.Z)<.001f);
            const bool Rise=Astray?Relative.Y<Landing.Height:Next.Phase==TEXT("climb")||Crown;
            Target=Rise?FVector3f(State.Position.X,Berth.Y+Landing.Height,State.Position.Z):
                   Astray?Berth+FVector3f(0.f,Landing.Height,FMath::Clamp(Relative.Z,0.f,Landing.GateDistance)):Gate;
            if(Rise){Cap=Landing.ClimbSpeed;Accel=3.6f;}
            Phase=Astray?TEXT("capture"):Rise?TEXT("climb"):TEXT("exit");
            Ends=!Rise&&Target==Gate;
            Next.Valid|=Astray;
        }else if(Phase==TEXT("descend")){
            Cap=Landing.DescentSpeed;Accel=3.6f;Ends=true;
        }else if(Phase==TEXT("align")){
            Target=Berth+FVector3f(0.f,Landing.Height,0.f);
        }else if(Next.Valid){
            // A little beside the low path: back onto it at this height, not once more round by the gate.
            const float On=Landing.GateDistance*float(WFLowFinal::advance(FMath::Max(0.f,Relative.Y-Drop)/(Landing.Height-Drop)));
            const float Beside=FMath::Sqrt(FMath::Square(Relative.X)+FMath::Square(Relative.Z-On));
            const bool Near=Low&&Relative.Y<Landing.Height-.01f&&Beside>.001f&&Beside<=30.f;
            Target=!Near?Gate:Relative.Y<2.99f?FVector3f(State.Position.X,Berth.Y+3.f,State.Position.Z):
                   FVector3f(Berth.X,State.Position.Y,Berth.Z+On);
            if(Near){Cap=13.f;Accel=4.8f;}
        }
        if(Next.Valid){
            Way=Target-State.Position;
            const float Length=Way.Size();
            if(Length>0.f)Along=Way/Length;
            Cap=FMath::Min(float(PropulsionLimit),Cap);
            if(Length>0.f&&!Helm104.Begin104(Along,Length,Cap,Accel,0.f,Delta)){if(Cruise)SurfacePhase=Phase;return true;}
            const auto Go=WFPadMotion::segment(Length,Speed,Cap,Accel,Delta);
            const bool There=Length<=Go.travel;
            Next.Position=There?Target:State.Position+Along*Go.travel;
            Next.Speed=There?0.f:Go.rate;
            Next.Phase=Phase;Next.Complete=Ends&&There;
        }
    }
    if(Arriving&&Next.Valid&&Ridge){
        // By 24 m there has been room for several position exchanges below
        // the 60 m descent threshold. Hover above the pad if they were lost.
        // On recovery we must send an airborne pose before reporting a dock.
        // Ask a braking distance ahead. Once waiting, do not creep up to the line.
        const bool Waiting=SurfacePhase==TEXT("slot_hold")||SurfacePhase==TEXT("radio_hold");
        const FVector3f Stop=Next.Position-Berth+Along*(FMath::Square(Next.Speed)/(2.f*WFHandover104::Drive)+(Waiting?1.f:0.f));
        if(!WFLane::Cross273(Stop.X)||!WFLane::ApproachLock271(Stop.Y,Stop.Z)||
           (Stop.Y<=24.f&&Along.Y<0.f&&!WFLane::CanFinishApproach())){
            Helm104.Hold104(Delta);
            SurfacePhase=WFLane::PrivateRoomOffline()?TEXT("radio_hold"):TEXT("slot_hold");
            Notice=SurfacePhase==TEXT("radio_hold")?TEXT("重连石脊 · 悬停中"):TEXT("确认降落 · 悬停中");
            return true;
        }
        if(Notice.StartsWith(TEXT("石脊候位 · "))||Notice==TEXT("等待石脊分配泊位")||Notice==TEXT("重连石脊 · 悬停中")||Notice==TEXT("确认降落 · 悬停中"))
            Notice.Reset();
    }
    if(Arriving&&Next.Valid&&Notice==TEXT("返回航路"))Notice.Reset();
    // Include the final landing attitude in the same sweep, before committing it.
    Proposed.Position=Next.Position;
    if(Next.Complete&&Arriving)Proposed.Yaw=Proposed.Pitch=Proposed.Roll=0;
    if(!Next.Valid||!SurfaceClearance||!SurfaceClearance(State.Position,Next.Position)||(SurfaceHullClearance&&!SurfaceHullClearance(State,Proposed))){
        Helm104.Barred104();return true;
    }
    State=Proposed;SurfacePhase=Next.Phase;ManualThrottle=0;Helm104.Course104(Along*Next.Speed);
    if(Next.Complete){
        SurfacePhase.Empty();Helm104.Course104(FVector3f::ZeroVector);
        if(Departing){Leg=TEXT("transit");Notice=TEXT("已离开起降区，继续自动航行。");}
        else{State.Dock=Destination;State.Yaw=State.Pitch=State.Roll=0;Cruise=Docking=false;if(!Checkpoint())State.Dock.Empty();else Notice=ArrivalNotice(true);}
    }
    return true;
}
