// Transient NullRHI world: actual components/material parameters, no player save.
auto Patrol386=[&]()->Map {
    using namespace WFFlightVisuals;
    using namespace WFPursuit;
    const auto Campaign=Json(R.Game->Session.Data());
    const bool WasStarted=R.Game->Started;
    R.Game->Started=false;
    ON_SCOPE_EXIT {R.EndPursuitPractice();R.Game->Started=WasStarted;};
    if(!R.FlightVisuals){R.FlightVisuals=R.GetWorld()->SpawnActor<AWayfarerFlightVisuals>();}
    if(!R.FlightVisuals||!R.FlightVisuals->Initialize())return Make({{"passed",false},{"reason","missing native flight assets"}});
    R.StartPursuitPractice(TEXT("patch"));
    auto& P=R.PursuitPractice.GetValue();
    auto Read=[&](){return A(R.FlightVisuals->Inspect(),"markers");};
    auto Validate=[&](double Gain){
        int Count=0;bool Ok=true;
        for(auto Value:Read()){
            auto Row=Value->AsObject();const auto Id=S(Row,"id");if(!Id.StartsWith(TEXT("range/patrol/")))continue;
            const auto XYZ=A(Row,"positionCm");const auto RGB=A(Row,"tint");
            const FVector Offset=Id.EndsWith(TEXT("/top"))?FVector(0,0,P.Field.PatrolRadius):
                FVector(0,Id.EndsWith(TEXT("/left"))?-P.Field.PatrolRadius:P.Field.PatrolRadius,0);
            const auto Expected=P.Heading.Quaternion().UnrotateVector((P.Field.Patrol.GetValue()+Offset-P.Run.Hauler.Position)*100.);
            const FVector Actual(XYZ[0]->AsNumber(),XYZ[1]->AsNumber(),XYZ[2]->AsNumber());
            Ok &= Expected.Equals(Actual,.02)&&FMath::IsNearlyEqual(N(Row,"intensity"),Gain,.0001)&&
                RGB.Num()==3&&RGB[0]->AsNumber()==1&&RGB[1]->AsNumber()==1&&RGB[2]->AsNumber()==1;
            ++Count;
        }
        return Count==3&&Ok&&B(R.FlightVisuals->Inspect(),"noCollision");
    };
    // Inspect at a finite 2.5km, all lamps below the retained 5km fade zone.
    P.Run.Hauler.Position=P.Field.Patrol.GetValue()-FVector(2500,0,0);
    bool Positions=true;int Cases=0;
    for(double Heading:{-150.,0.,67.})for(double Time:{0.,.299,.301,1.199,1.201,2.701}){
        P.Heading=FRotator(0,Heading,0);P.Elapsed=Time;R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);
        Positions &= Validate(FMath::Fmod(Time,1.2)<.3?0.:6.);++Cases;
    }
    P.Elapsed=.1;P.Paused=true;R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);
    const auto Before=Json(R.FlightVisuals->Inspect());
    R.UpdatePursuitPractice(.1f,FVector3f::ZeroVector,0);
    const bool Paused=P.Elapsed==.1&&Before==Json(R.FlightVisuals->Inspect());
    P.Run.Result=EResult::Patrol;R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);const bool Reached=Validate(6);
    P.Run.Result=EResult::MissedGate;R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);const bool Missed=Validate(1);
    // Switch without destroying the renderer: top slot must not leak into other modes.
    R.StartPursuitPractice(TEXT("light"));bool Other=true;
    for(auto Value:Read())Other &= !S(Value->AsObject(),"id").StartsWith(TEXT("range/patrol/"));
    R.EndPursuitPractice();bool Clean=true;
    for(auto Value:Read())Clean &= !S(Value->AsObject(),"id").StartsWith(TEXT("range/"));
    const bool Restore=Json(R.Game->Session.Data())==Campaign&&!R.PursuitPractice.IsSet();
    return Make({{"passed",Positions&&Paused&&Reached&&Missed&&Other&&Clean&&Restore},
        {"transformsAndPulse",Positions},{"sampleCases",Cases},{"pauseFrozen",Paused},{"arrivalConstant",Reached},
        {"missedConstant",Missed},{"otherPracticeClean",Other},{"campaignMarkersRestored",Clean},{"campaignPreserved",Restore}});
};
Set(Measurements,"patrol386",Patrol386());
