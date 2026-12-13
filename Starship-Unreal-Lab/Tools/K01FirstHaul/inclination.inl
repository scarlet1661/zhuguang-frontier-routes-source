// Attitude relative to the local navigation frame. The ship is fixed on the glass.
// Project the frame's transverse and vertical axes into the head-on view.
// No fake terrain, azimuth, inertial drift or banking during yaw.
constexpr double Left=259.,RightEdge=765.,Top=127.,Bottom=418.,CX=512.,CY=273.;
const double Ux=FMath::Sin(S.Bank),Uy=FMath::Cos(S.Bank);
const double Deg=4.55;
const auto ColdSky=Ink(TEXT("12394a")),Nadir=Ink(TEXT("17232c"));
const auto Lit=Ink(TEXT("92d8de")),LineMetal=Ink(TEXT("65838e")),Datum=Ink(TEXT("ffc46a"));
const bool Awake=S.DynamicVisible||S.Docked;
const double PitchShift=S.Pitch*Deg;
auto XY=[&](double Across,double Above){
    const double Drop=PitchShift-Above*Deg;
    return FVector2D(CX+Across*Uy-Drop*Ux,CY+Drop*Uy+Across*Ux);
};
auto InGlass=[](const FVector2D& Pt,double Margin=0.){
    return Pt.X>=Left+Margin && Pt.X<=RightEdge-Margin && Pt.Y>=Top+Margin && Pt.Y<=Bottom-Margin;
};
auto Stroke=[&](const FVector2D& A,const FVector2D& B,FLinearColor Tint,float Width=1.7f){
    if(InGlass(A)&&InGlass(B))Line(A.X,A.Y,B.X,B.Y,Tint,Width);
};
Box(Left,Top,RightEdge-Left,Bottom-Top,Nadir);
if(Awake){
    // Fill clipped sky with strips parallel to the horizon's dominant axis, then
    // draw the reference line analytically to avoid a jagged edge under roll.
    const bool Rows=FMath::Abs(Ux)>.70710678;
    const double Start=Rows?Top:Left,Span=Rows?(Bottom-Top):(RightEdge-Left);
    const double Half=Rows?(CX-Left):(CY-Top);
    const double MidCoord=Rows?CY:CX;
    const double Dir=Rows?Ux:-Uy;
    constexpr int Count=85;
    const double Step=Span/Count;
    for(int L=0;L<Count;++L){
        const double A=Start+Step*L;
        const double T=(A+Step*.5-MidCoord);
        const double Cross=(PitchShift+(Rows?-Uy:Ux)*T);
        const double Edge=FMath::Clamp(-Cross/Dir,-Half,Half);
        const double Len=Dir>0?Half-Edge:Half+Edge;
        if(Len<.05)continue;
        const double Low=Dir>0?Edge:-Half;
        if(Rows)Box(CX+Low,A,Len,Step+.05,ColdSky);
        else Box(A,CY+Low,Step+.05,Len,ColdSky);
    }
    auto Rail=[&](double Across1,double Across2,double Above,FLinearColor Colour,float Width){
        // Intersect a parallel of pitch with the instrument aperture.
        const auto P=XY(0,Above);
        auto Clip=[&](double A,double V,double Lo,double Hi){
            if(FMath::Abs(V)<.000001)return A>=Lo&&A<=Hi;
            double From=(Lo-A)/V,To=(Hi-A)/V;
            Across1=FMath::Max(Across1,FMath::Min(From,To));
            Across2=FMath::Min(Across2,FMath::Max(From,To));
            return Across1<Across2;
        };
        if(!Clip(P.X,Uy,Left+2.,RightEdge-2.)||!Clip(P.Y,Ux,Top+2.,Bottom-2.))return;
        Stroke(XY(Across1,Above),XY(Across2,Above),Colour,Width);
    };
    for(int N=-18;N<=18;++N){
        if(FMath::Abs(S.Pitch-N*5.)>65.)continue;
        if(N==0){
            Rail(-330.,330.,0.,Lit,3.f);
            continue;
        }
        const int SpanSide=N%2 ? 41:76;
        for(int Side:{-1,1}){
            const int A=Side<0?-SpanSide:19,B=Side<0?-19:SpanSide;
            if(N<0 && N%2==0){
                Rail(A,A+23,N*5.,LineMetal,2.f);Rail(B-23,B,N*5.,LineMetal,2.f);
            }else Rail(A,B,N*5.,N%2?LineMetal:Sub,2.f);
            if(N%2==0){
                const auto Q=XY(Side*SpanSide,N*5.);
                Stroke(Q,XY(Side*SpanSide,N*5.-(N>0?1.35:-1.35)),Sub);
                const auto Mark=XY(Side*102.,N*5.);
                if(InGlass(Mark,21.)&&FMath::Abs(Mark.Y-CY)>12.)
                    Text(Mark.X-15,Mark.Y,FString::Printf(TEXT("%d"),FMath::Abs(N)*5),19,Sub,31);
            }
        }
    }
    // Rolling heading tape, locked to bearings rather than to individual frames.
    const int BaseIndex=FMath::FloorToInt(S.Heading/5.);
    for(int I=BaseIndex-9;I<=BaseIndex+10;++I){
        const double X=CX+5.6*(5.*I-S.Heading);
        if(X<Left+15||X>RightEdge-15)continue;
        Line(X,124,X,(I%3)?117:111,Marks,2);
        if(!(I%3)&&FMath::Abs(X-CX)>63.)
            Text(X-19.,90,FString::Printf(TEXT("%03d"),(I*5+360)%360),21,Sub,45);
    }
    Box(CX-42,66,84,42,Rule);
    Text(CX-32,86,FString::Printf(TEXT("%03d"),FMath::RoundToInt(S.Heading)%360),31,Teal,66);
    Line(502,108,512,118,Teal,3);Line(522,108,512,118,Teal,3);
    // Sight has relief on top of the scale.
    for(int Pass=0;Pass<2;++Pass){
        const auto Hue=Pass?Datum:Bg;
        const float Weight=Pass?4.f:9.f;
        for(int Side:{-1,1}){
            Line(CX+Side*100,CY,CX+Side*56,CY,Hue,Weight);
            Line(CX+Side*56,CY,CX+Side*45,CY+12,Hue,Weight);
            Line(CX+Side*45,CY+12,CX+Side*27,CY+12,Hue,Weight);
        }
    }
    Box(CX-7,CY-7,14,14,Bg);Box(CX-4,CY-4,8,8,Datum);
}
for(int Side:{-1,1}){
    const double X=Side<0?Left:RightEdge;
    Line(X,Top,X,Bottom,LineMetal,1.6f);
    for(int I:{-1,1}){
        const double Y=I<0?Top:Bottom;
        Line(X,Y,X-24*Side,Y,Marks,2);Line(X,Y,X,Y-18*I,Marks,2);
    }
}
const double Unit=S.Speed>=1.e6?1.e6:S.Speed>=1.e4?1.e3:1.;
const double Scaled=S.Speed/Unit;
const auto Rate=S.Speed>=100&&Unit==1.?FString::Printf(TEXT("%.0f"),Scaled):FString::Printf(TEXT("%.1f"),Scaled);
Text(28,99,TEXT("相对速度"),25,Sub,173);
Text(975,99,TEXT("俯仰角"),25,Sub,178,true);
for(int Ax=0;Ax<2;++Ax){
    const double X=Ax?793:231;
    const double Val=Ax?S.Pitch:Scaled;
    const double Interval=Ax?5.:Scaled>200?50.:Scaled>35?10.:Scaled>7?5.:1.;
    const int Bin=FMath::FloorToInt(Val/Interval);
    const double D=Ax?1.:-1.;
    Line(X,143,X,345,Rule,2);
    for(int I=Bin-5;I<Bin+6;++I){
        const double Y=226+(Val/Interval-I)*23.;
        if(Y<142||Y>343||(!Ax&&I<0)||Ax&&FMath::Abs(I)>18||!Awake)continue;
        Line(X,Y,X+D*(I%2?10.:19.),Y,I%2?Dim:Marks,1.8f);
    }
    Line(X-D*10.,224.,X,234.,Datum,3);Line(X,234.,X-D*10.,244.,Datum,3);
}
Text(201,232,Awake?Rate:TEXT("—"),61,Main,186,true);
Text(201,289,Unit>1000.?TEXT("Mm/s"):Unit>1.?TEXT("km/s"):TEXT("m/s"),25,Marks,136,true);
Text(829,232,Awake?FString::Printf(TEXT("%+d°"),FMath::RoundToInt(S.Pitch)):FString(TEXT("—")),58,Main,176);
Line(29,353,224,353,Rule);Line(800,353,995,353,Rule);
Text(29,386,TEXT("货舱"),23,Marks,53);
Text(224,386,FString::Printf(TEXT("%d/%d U"),S.Units,S.Capacity),26,Teal,140,true);
Text(800,386,TEXT("横滚"),23,Marks,57);
Text(994,386,Awake?FString::Printf(TEXT("%+d°"),FMath::RoundToInt(-FMath::RadiansToDegrees(S.Bank))):FString(TEXT("—")),28,Teal,124,true);
Line(28,442,996,442,Rule,2);
Text(30,474,S.Docked?S.CurrentPort:S.Auto?TEXT("自动导航"):S.Mode,28,Main,236);
if(S.Offset>.01&&S.ModeId==TEXT("rejoin"))Text(282,474,FString(TEXT("偏航 "))+WFUI225::Metres(S.Offset),25,Warn,334);
else if(S.Limited)Text(278,474,FString::Printf(TEXT("限速  %.0f m/s"),S.Limit),24,Warn,330);
else if(S.Docked&&S.NextId!=TEXT("choose"))Text(273,474,S.Next,24,Sub,359);
else Text(292,474,TEXT("当地水平"),22,Marks,196);
Text(667,474,S.ContractDestination.IsEmpty()?TEXT("目的地"):TEXT("交付地"),23,Marks,95);
Text(996,474,S.ContractDestination.IsEmpty()?S.Destination:S.ContractDestination,30,Main,225,true);
