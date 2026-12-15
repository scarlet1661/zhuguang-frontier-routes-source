// Relative direction, not another range or a second copy of the action
// strip. Heading here is in the pilot frame. The central chart faces the dock.
const double Az=S.Guide.RightDegrees, Elev=S.Guide.UpDegrees;
const bool ArrivedAtPoint=S.Guide.Distance<.5;
const bool Polar=FMath::Abs(Elev)>=89.5;
const auto Fine=Ink(TEXT("476572"));
Text(28,28,TEXT("泊位方向"),32,Main,417);
if(ArrivedAtPoint){
    Text(28,250,TEXT("已到引导点"),37,Teal,272);
}else{
    // Plot angular position on a constant radius. Distance lives on
    // the centre glass. Split the outer scale at the ship's centreline.
    constexpr double CX=527.,CY=279.,R=158.;
    auto At=[&](double degrees,double radius){
        const double rad=FMath::DegreesToRadians(degrees);
        return FVector2D(CX+FMath::Sin(rad)*radius,CY-FMath::Cos(rad)*radius);
    };
    auto Spoke=[&](double angle,double start,double end,FLinearColor c,double thickness){
        const auto P=At(angle,start),Q=At(angle,end);
        Line(P.X,P.Y,Q.X,Q.Y,c,thickness);
    };
    for(int i=0;i<72;++i){
        const auto U=At(i*5.,R),V=At((i+1)*5.,R);
        Line(U.X,U.Y,V.X,V.Y,Fine,1.65);
        if(!(i%2))Spoke(i*5.,R-(i%6?8.:18.),R,i%6?Fine:Marks,i%6?1.65:2.6);
    }
    for(int d=0;d<360;d+=90)Spoke(d,39.,129.,Rule,1.8);
    // Bow and two chines of the ship remain fixed when the target swings past.
    for(double sign:{-1.,1.}){
        Line(CX,CY-26,CX+sign*17,CY+19,Main,3.9);
        Line(CX+sign*17,CY+19,CX,CY+11,Main,3.9);
    }
    Text(516,90,TEXT("艏"),24,Sub,44);
    Text(516,466,TEXT("艉"),24,Sub,44);
    Text(311,279,TEXT("左"),24,Sub,40);
    Text(716,279,TEXT("右"),24,Sub,40);
    if(!Polar){
        Spoke(Az,45.,144.,Teal,2.5);
        const auto T=At(Az,R);
        Box(T.X-13,T.Y-13,26,26,Field);
        for(double sign:{-1.,1.}){
            Line(T.X,T.Y-12,T.X+sign*12,T.Y,Teal,4);
            Line(T.X,T.Y+12,T.X+sign*12,T.Y,Teal,4);
        }
    }
    auto Angle=[](double deg,const TCHAR* minus,const TCHAR* plus){
        const int n=FMath::RoundToInt(FMath::Abs(deg));
        if(!n)return FString(TEXT("0°"));
        return FString::Printf(TEXT("%s %d°"),deg<0.?minus:plus,n);
    };
    Text(28,144,TEXT("水平角"),26,Marks,221);
    Text(28,209,Polar?FString(TEXT("—")):Angle(Az,TEXT("左"),TEXT("右")),52,Main,258);
    Line(28,273,251,273,Rule,2);
    Text(28,325,TEXT("俯仰角"),26,Marks,244);
    Text(28,392,Angle(Elev,TEXT("下"),TEXT("上")),52,Main,247);
    // The diamond is aim, the line is the ship's plane. It remains readable
    // while passing directly over/under the point, where azimuth is undefined.
    Line(875,118,875,440,Fine,2);
    for(int i=-6;i<=6;i++){
        const double v=279.+26.5*i;
        Line(875,v,875+(i%3?11.:25.),v,i?Fine:Main,i?1.7:3.);
    }
    Text(920,118,TEXT("上"),24,Sub,57);Text(920,440,TEXT("下"),24,Sub,57);
    const double y=279.-FMath::Clamp(Elev,-90.,90.)*(159./90.);
    Line(828,y,863,y,Teal,4);
    Line(863,y,848,y-10,Teal,4);Line(863,y,848,y+10,Teal,4);
}
