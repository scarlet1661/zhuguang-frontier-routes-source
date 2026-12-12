// The seated eye only sees the top of the primary glass while looking out.
auto RouteRail=[&](){
    const bool Local=LocalBerth(S);
    const bool Near=Local&&S.DynamicVisible&&S.Guide.Valid;
    const bool Running=S.DynamicVisible&&S.Eta>=0;
    const bool Slowing=Near && S.HasApproachTrend && S.SpeedChange<-.32;
    const bool Brake=Near&&S.Approach.BrakeAdvised();
    const auto ResultColor=Brake||S.ModeId==TEXT("save_failed")||S.ModeId==TEXT("data_error")?Warn:Teal;
    Box(0,0,1024,56,Ink(TEXT("19262b")));
    Line(26,55,998,55,Rule,1);
    Text(24,27,S.Destination,37,Main,226);
    FString Mode=S.Mode;
    if(S.AlertId==TEXT("ramp"))Mode=TEXT("舷梯收起中");
    else if(Near&&S.ModeId==TEXT("docking")){
        const double Remaining=FMath::Abs(FRotator::NormalizeAxis(S.Heading));
        if(Remaining>.5)Mode=FString::Printf(TEXT("调头  %d°"),FMath::CeilToInt(Remaining));
        else if(FMath::Abs(S.Guide.RightDegrees)>120.)Mode=TEXT("倒入泊位");
        else Mode=TEXT("泊位对准");
    }
    Text(267,27,Mode,30,S.AlertId==TEXT("ramp")?Warn:Sub,197);
    if(Near){
        // Closing range and braking must not share an axis. A long thin mark
        // approaches the right hand stop, and only the speed has a trend chevron.
        Text(703,27,WFUI225::Metres(S.Guide.Distance),37,Main,218,true);
        Line(25,54,25+971*(1.-FMath::Clamp(S.Guide.Distance/400.,0.,1.)),54,ResultColor,4);
        if(Slowing||Brake) {
            Line(741,21,750,34,ResultColor,4);
            Line(750,34,759,21,ResultColor,4);
        }
    }else if(Running){
        if(S.Phase==TEXT("orbital_arrive")){
            Text(703,27,S.Distance,31,Main,230,true);
        }else Text(703,27,FString::Printf(TEXT("距进近  %d s"),FMath::CeilToInt(S.Eta)),29,Main,229,true);
        Line(27,54,27+970*FMath::Clamp(S.Progress,0.,1.),54,Teal,3);
    }else if(S.DynamicVisible&&S.ModeId==TEXT("rejoin")){
        Text(703,27,TEXT("偏航  ")+WFUI225::Metres(S.Offset),31,Warn,228,true);
    }else if(S.DynamicVisible)Text(703,27,S.Auto?TEXT("自动"):TEXT("手动"),30,Teal,220,true);
    const double V=S.Speed;
    const auto Speed=!S.DynamicVisible||!FMath::IsFinite(V)?FString(TEXT("—")):
        V>=1.e6?FString::Printf(TEXT("%.1f Mm/s"),V/1.e6):
        V>=1.e4?FString::Printf(TEXT("%.1f km/s"),V/1000.):
        V>=100?FString::Printf(TEXT("%.0f m/s"),V):FString::Printf(TEXT("%.1f m/s"),V);
    Text(999,27,Speed,36,ResultColor,227,true);
};