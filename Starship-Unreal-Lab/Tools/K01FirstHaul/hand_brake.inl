if(!S.Auto){
    // Cross-track is independent from heading. Retain the recommended
    // aligning vector at the pilot's eye when outside the lane.
    const auto& Tip=S.Approach;
    const bool Stop=Tip.BrakeAdvised();
    const double SideM=FMath::Abs(Tip.BerthOffset.X);
    const TCHAR* Axis=Tip.OffsetSide<0?TEXT("偏左"):Tip.OffsetSide>0?TEXT("偏右"):TEXT("横偏");
    Text(34,476,TEXT("船身"),25,Sub,80);
    Text(119,475,FString::Printf(TEXT("%s %.1f m"),Axis,SideM),29,Tip.OffCentre?Gold:Teal,218);
    const bool HasHeight=FMath::Abs(Tip.BerthOffset.Y)>=.05f;
    if(HasHeight)Text(339,476,FString::Printf(TEXT("%s %.1f m"),Tip.BerthOffset.Y>0.f?TEXT("高出"):TEXT("低于"),
        FMath::Abs(Tip.BerthOffset.Y)),27,Sub,200);
    if(Tip.Alignment.Valid){
        double x=Tip.Alignment.RightDegrees,y=Tip.Alignment.UpDegrees;
        const double span=FMath::Max(15.,FMath::Max(FMath::Abs(x),FMath::Abs(y)));
        const double Base=HasHeight?574.:433.;
        const double Width=HasHeight?31.:66.;
        Line(Base-Width,476,Base+Width,476,Dim,2);
        Line(Base,454,Base,499,Dim,2);
        const double u=Base+(Width-5.)*x/span,v=476.-19.*y/span;
        Box(u-5.,v-5.,10.,10.,Gold);
    }
    if(Stop&&S.ModeId!=TEXT("braking")&&!Decel)Text(990,476,TEXT("X  减速"),31,Warn,220,true);
    else if(S.Speed>.05){
        Text(621,476,TEXT("制动距离"),25,Sub,151);
        Text(990,476,WFUI225::Metres(Tip.BrakeMetres),30,Main,211,true);
    }
    return Layer;
}
