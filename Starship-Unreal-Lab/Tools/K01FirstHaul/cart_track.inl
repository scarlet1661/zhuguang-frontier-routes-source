// The common dock track ends at the rack. Park is a separate confirmed state,
// not the last metre of the rack approach. Keep the custom ship drawing intact.
if(!Cargo.UsesCustomRig()){
    const bool Moving=Cargo.Busy();
    const bool AtRest=!Moving;
    const float Pos=FMath::Clamp(Cargo.RoverPosition.X,0.f,25.5f);
    const float Lift=6.44f;
    constexpr float Column=662.f;
    constexpr float Stop[]={38.f,113.f,212.f,281.f};
    const float Y0=AtRest?Stop[3]:Pos<=Lift?
        FMath::Lerp(Stop[0],Stop[1],Pos/Lift):
        FMath::Lerp(Stop[1],Stop[2],(Pos-Lift)/(25.5f-Lift));
    Line(Column,Stop[0],Column,Stop[2],Rule,2.f);
    for(float y=Stop[2]+8.f;y<Stop[3]-10.f;y+=13.f)Line(Column,y,Column,y+6,Rule);
    Line(631,Stop[0],Column,Stop[0],Rule,2);
    const TCHAR* Names[]={TEXT("货舱"),TEXT("货梯"),TEXT("仓库"),AtRest?TEXT("已归位"):TEXT("归位点")};
    for(int i=0;i<4;++i){
        bool Here=FMath::Abs(Y0-Stop[i])<=13.f;
        Line(Column-4,Stop[i],Column+4,Stop[i],Here?Ink:Rule,5);
        Text(694,Stop[i]-15,Names[i],18,Here?Ink:Dim);
    }
    if(Moving&&Cargo.RoverVisible){
        const auto Paint=Cargo.Waiting?Amber:Ink;
        Line(Column-14,Y0+2,Column+14,Y0+2,Paint,9);
        Line(Column-12,Y0+11,Column-5,Y0+11,Paint,6);
        Line(Column+5,Y0+11,Column+12,Y0+11,Paint,6);
        if(Cargo.CarrierVisible&&Cargo.HasCarrier()){
            const float P=Motion&&Outbound?Motion->Progress(WFWorkbenchMotion::ECue::Grip):1.f;
            const float Top=Y0-12-7*FMath::Pow(1-P,3.f);
            Line(Column-10,Top,Column+10,Top,Amber,14);
        }
        if(Cargo.Waiting)for(float Offset:{-3.f,3.f})
            Line(Column+Offset,Y0-2,Column+Offset,Y0+5,Rule,2.5f);
    }else if(AtRest){
        Line(652,Stop[3]-1,660,Stop[3]+6,Ink,3.5);
        Line(660,Stop[3]+6,674,Stop[3]-10,Ink,3.5);
    }
}
