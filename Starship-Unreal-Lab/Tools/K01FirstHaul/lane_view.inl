    // Rotation is continuous. The measured lane and the berth rotate
    // about the ship's plan, so lateral offset uses the same port/starboard
    // convention as the ship's contact strip, even on the inbound heading.
    Box(440,74,557,351,Ink(TEXT("102027")));
    Text(462,101,TEXT("艏向上"),23,Sub,126);
    Text(974,101,FString::Printf(TEXT("航向  %03d°"),FMath::RoundToInt(S.Heading)%360),24,Main,189,true);
    constexpr double CX=718.,CY=258.,Width=58.;
    const double cs=FMath::Cos(YawRad),sn=FMath::Sin(YawRad);
    const auto TurnPlan=[&](double ex,double south){
        return FVector2D(CX+cs*ex+sn*south,CY-sn*ex+cs*south);
    };
    const double BowRange=FMath::Abs(double(S.BerthDelta.Z));
    const double ScaleRange=FMath::Max(300.,BowRange);
    const auto StationY=[&](double metres){
        return 85.-179.*FMath::Sqrt(FMath::Clamp(metres/ScaleRange,0.,1.));
    };
    const auto DrawPlan=[&](double x1,double y1,double x2,double y2,FLinearColor c,double weight){
        auto p=TurnPlan(x1,y1),q=TurnPlan(x2,y2);
        Line(p.X,p.Y,q.X,q.Y,c,weight);
    };
    for(int k=0;k<10;++k)DrawPlan(0.,-103.+18.*k,0.,-95.+18.*k,Rule2,2);
    for(int f:{-1,1}){
        double u=Width*f;
        DrawPlan(u,-120.,u,55.,Rule2,2.);
        DrawPlan(u,56.,u,108.,Teal,4.);
        DrawPlan(u,108.,u*.42,108.,Teal,4.);
        DrawPlan(u,62.,u+12.*f,50.,Teal,3.);
        double y=StationY(S.TurnGate);
        DrawPlan(u*.88,y,u*1.3,y,Dim,2.);
    }
    const auto LockText=TurnPlan(0.,121.);
    Text(LockText.X+23.,LockText.Y,TEXT("泊位"),22,Teal,80,true);
    // Ship outline and the chevron show the bow, not a steering command.
    const auto Here=TurnPlan(Width*FMath::Clamp(double(S.BerthDelta.X)/FWayfarerFlight::StationLineBand,-1.41,1.41),StationY(-S.BerthDelta.Z));
    auto Pose=[&](double Starboard,double Longitudinal){
        return Here+FVector2D(Starboard*.81,-Longitudinal*.81);
    };
