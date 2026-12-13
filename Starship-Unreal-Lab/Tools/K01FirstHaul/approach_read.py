"""A one-second lead on the airspeed tape. Match the active trajectory and
propulsion clock; never extrapolate after the navigation handover or on manual."""
def install(read,write,unit,patch,version):
    f='WayfarerInterface225.h'
    a='bool HasBerthPlot=false;'
    write(f,patch(read(f),a,a+'\n        double ApproachLeadSpeed=-1.;'))
    f='WayfarerInterface225.cpp'
    s=patch(read(f),'#include "WayfarerSmoothFlight.h"','#include "WayfarerSmoothFlight.h"\n#include "WayfarerFlightPath.h"')
    a='R.Guide=WFGuide::Stellar(P,S0);'
    s=patch(s,a,a+'''
            if(R.DynamicVisible&&R.Auto&&R.Phase==TEXT("orbital_arrive")&&P.Smooth&&P.Smooth->RecordRules>=6&&
               S0.Smooth&&S0.Smooth->Mode==WFSmoothFlight::EMode::Auto&&F.PropulsionLimit>0){
                // Sample both endpoints of the same path the pilot is flying.
                // Do not announce deceleration while still gaining speed at exit.
                const double Rate=F.PropulsionLimit/180.;
                const double At=S0.Elapsed;
                if(At+Rate<P.Duration() && FMath::Abs(S0.Smooth->RouteRate-Rate)<.00001){
                    const auto Now=WFFlightPath::Sample(*P.Smooth,At);
                    const auto Ahead=WFFlightPath::Sample(*P.Smooth,At+Rate);
                    if(Now.Valid&&Ahead.Valid&&Now.Velocity.Dot(Now.Acceleration)<0.&&
                       FMath::Abs(Now.Velocity.Size()*Rate-R.Speed)<.1&&Ahead.Velocity.Size()*Rate<R.Speed-1.)
                        R.ApproachLeadSpeed=Ahead.Velocity.Size()*Rate;
                }
            }''')
    write(f,s)
    f='WayfarerInstrument225.h'
    s=patch(read(f),'if(V.HasApproachTrend)Key+=', '''if(V.ApproachLeadSpeed>=0)Key+=FString::Printf(TEXT("|rate%.0f"),V.ApproachLeadSpeed);
        if(V.HasApproachTrend)Key+=''')
    s=patch(s,'FString Mode=S.Mode;','FString Mode=S.ApproachLeadSpeed>=0.?FString(TEXT("减速进近")):S.Mode;')
    write(f,s)
    f='WayfarerKestrelDisplayFace.inl'
    s=read(f)
    a='else Text(292,474,TEXT("当地水平"),22,Marks,196);'
    s=patch(s,a,'''else if(S.ApproachLeadSpeed>=0.){
        Text(282,474,FString::Printf(TEXT("1 秒后约  %.0f m/s"),S.ApproachLeadSpeed),28,Teal,352);
    }'''+a)
    a='Line(X-D*10.,224.,X,234.,Datum,3);'
    s=patch(s,a,'''if(!Ax&&S.ApproachLeadSpeed>=0.){
            const double Down=FMath::Min(106.,(S.Speed-S.ApproachLeadSpeed)/Interval*23.);
            if(Down>=12.) {
                const double EndY=234.+Down;
                Line(X,237.,X,EndY,Teal,4);
                Line(X-9.,EndY-10.,X,EndY,Teal,4);
                Line(X+9.,EndY-10.,X,EndY,Teal,4);
            }
        }
        '''+a)
    write(f,s)
