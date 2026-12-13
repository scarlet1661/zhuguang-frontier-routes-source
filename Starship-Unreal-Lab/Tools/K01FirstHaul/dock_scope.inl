// Reversing into a freight berth. The turning pad is a real navigation
// waypoint. Plot normal approach, turn and reverse from one telemetry frame.
// The manual pilot keeps cross-track advice and the stopping-distance display.
if(Flightdeck && S.Auto && S.FreightStrip && S.DynamicVisible && S.Alert.IsEmpty() && S.HasBerthPlot
    && (S.ModeId==TEXT("cruise") || S.ModeId==TEXT("docking") || S.ModeId==TEXT("arrive"))){
    RouteRail();
    const auto Rule2=Ink(TEXT("41616a")),Gold=Ink(TEXT("ffbd64"));
    const double YawDeg=FRotator::NormalizeAxis(S.Heading);
    const double YawRad=FMath::DegreesToRadians(YawDeg);
    const double Turn=FMath::Abs(YawDeg);
    const double Range=S.Guide.Distance;
    const bool Turning=S.ModeId==TEXT("docking")&&Turn>.5;
    const bool Reversing=S.ModeId==TEXT("docking")&&!Turning&&S.BerthDelta.Z<0;
    const bool Decel=S.HasApproachTrend && S.SpeedChange<-.32 && S.Speed>.05;
    const int Stage=Turning?1:Reversing?2:0;
    Text(34,102,TEXT("进港速度"),26,Sub,172);
    Text(399,105,(Decel?TEXT("减速"):Turning?TEXT("调头"):Reversing?(S.Speed<.06?TEXT("准备倒泊"):TEXT("倒入")):TEXT("对准")),28,Teal,163,true);
    Text(266,184,S.Speed>=100.?FString::Printf(TEXT("%.0f"),S.Speed):FString::Printf(TEXT("%.1f"),S.Speed),83,Main,234,true);
    Text(294,201,TEXT("m/s"),35,Sub,115);
    Line(34,242,397,242,Rule,2);
    const double Along=FMath::Clamp(S.Speed/40.,0.,1.);
    if(Along>.0005)Box(34,235,363.*Along,6,Decel?Teal:Sub);
    for(int I=0;I<=20;++I){
        const double X=34.+I*18.15;
        Line(X,246,X,I%5?251:258,Rule2,1.5);
    }
    const FString Stage1=Turning?TEXT("转正后倒泊"):Reversing?(Decel?TEXT("减速入位"):TEXT("船尾朝向泊位")):TEXT("前方调头区");
    Text(33,312,Stage1,38,Main,372);
    if(Turning){
        Text(35,379,TEXT("待转"),26,Sub,125);
        Text(398,373,FString::Printf(TEXT("%d°"),FMath::CeilToInt(Turn)),42,Gold,235,true);
    }else if(!Reversing){
        Text(35,379,TEXT("距调头区"),26,Sub,138);
        Text(398,373,WFUI225::Metres(FMath::Max(0.,-double(S.BerthDelta.Z)-S.TurnGate)),40,Main,220,true);
    }else{
        Text(35,379,TEXT("距泊位"),26,Sub,136);
        Text(398,373,WFUI225::Metres(Range),40,Teal,220,true);
    }
    // Top view. A square-root range scale provides a legible final ten metres.
    const double X0=723.,Metric=FMath::Max(300.,FMath::Abs(double(S.BerthDelta.Z)));
    const auto At=[&](double D){return 366.-228.*FMath::Sqrt(FMath::Clamp(D/Metric,0.,1.));};
    const double Gate=At(S.TurnGate);
    Box(440,74,557,351,Ink(TEXT("102027")));
    Box(X0-77,85,154,280,Ink(TEXT("112932")));
    Text(462,101,TEXT("俯视"),23,Sub,113);
    Text(974,101,FString::Printf(TEXT("航向  %03d°"),FMath::RoundToInt(S.Heading)%360),24,Main,189,true);
    for(int I=0;I<12;++I)Line(X0,99+I*24.,X0,108+I*24.,Rule2,2);
    for(int T:{1,-1}){
        const double X=X0+T*77.;
        Line(X,98,X,318,Rule2,1.7);
        Line(X,332,X,389,Teal,4);Line(X,389,X-T*37,389,Teal,4);
        Line(X+18*T,330,X,346,Teal,3);
        for(int Y:{152,180,286}){
            Line(X+T*23.,Y-9.,X+T*33.,Y+2.,Dim,2.5f);
            Line(X+T*33.,Y+2.,X+T*43.,Y-9.,Dim,2.5f);
        }
        Line(X0+T*59.,Gate,X0+T*118.,Gate,Turning?Gold:Dim,2.5f);
    }
    Text(581,Gate,TEXT("调头区"),23,Turning?Gold:Sub,116,true);
    Text(581,362,TEXT("泊位"),23,Reversing?Teal:Sub,115,true);
    for(int D:{10,90,250}){
        const double Y=At(D);
        Line(863,Y,878,Y,Dim,2);Text(887,Y,FString::Printf(TEXT("%d m"),D),22,Sub,96);
    }
    const double U=X0+FMath::Clamp(double(S.BerthDelta.X)*2.2,-86.,86.);
    const double V=At(-S.BerthDelta.Z);
    auto Pose=[&](double Starboard,double Longitudinal){
        return FVector2D(U+Starboard*FMath::Cos(YawRad)+Longitudinal*FMath::Sin(YawRad),
            V+Starboard*FMath::Sin(YawRad)-Longitudinal*FMath::Cos(YawRad));
    };
    for(int I:{-1,1}){
        const FVector2D P[]={{0,39},{I*13.,27},{I*13.,-2},{I*21.,-8},{I*21.,-29},{I*7.,-29},{I*7.,-23},{0,-23}};
        auto Prev=Pose(P[0].X,P[0].Y);
        for(int J=1;J<UE_ARRAY_COUNT(P);++J){
            const auto Next=Pose(P[J].X,P[J].Y);
            Line(Prev.X,Prev.Y,Next.X,Next.Y,Main,3);Prev=Next;
        }
        const auto A=Pose(I*9.,15),B=Pose(0,24.);
        Line(A.X,A.Y,B.X,B.Y,Gold,4);
        const auto C=Pose(I*10.,-34.),D=Pose(I*18.,-34.);
        Line(C.X,C.Y,D.X,D.Y,Teal,3);
    }
    Line(30,447,995,447,Rule,2);
    const TCHAR* Phases[]={TEXT("进港"),TEXT("调头"),TEXT("倒泊")};
    for(int I=0;I<3;++I){
        const double X=37+I*165.;
        Box(X,471,12,12,I==Stage?Gold:I<Stage?Teal:Rule2);
        Text(X+23,476,Phases[I],27,I==Stage?Main:I<Stage?Teal:Sub,101);
    }
    Text(993,476,S.NextId==TEXT("can_leave")?TEXT("自动停靠   可离座"):S.Next,26,Teal,445,true);
    return Layer;
}
