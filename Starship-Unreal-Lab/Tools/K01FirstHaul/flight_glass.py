"""One purpose per physical instrument, in both hand flight and autopilot.
Do not change the shared waypoint solver, inputs, warnings or account state."""
def apply(read,write,unit,patch,version):
    f='WayfarerInstrument225.h'
    s=read(f)
    k='if(Screen==3){'
    s=patch(s,k,k+'''
            if(LocalBerth(V)&&V.DynamicVisible){
                if(V.Guide.Distance<.5)return TEXT("泊位方向\\n已到引导点");
                return FString::Printf(TEXT("泊位方向\\n水平角 %+.0f°\\n俯仰角 %+.0f°"),
                    V.Guide.RightDegrees,V.Guide.UpDegrees);
            }''')
    k='if(Flightdeck&&(Index==2||Index==3)){'
    s=patch(s,k,k+'''
            if(Index==3)Key+=FString::Printf(TEXT("|local:%d:%d:%d"),LocalBerth(V),
                V.Guide.Distance<.5,FMath::Abs(V.Guide.UpDegrees)>=89.5);''')
    k='if(Flightdeck && S.Auto && S.FreightStrip && S.DynamicVisible && S.Alert.IsEmpty() && S.HasBerthPlot'
    s=patch(s,k,'''const bool HandPlot=Flightdeck && !S.Auto && S.HasBerthPlot && S.DynamicVisible &&
        S.Approach.Valid && S.Approach.StationBerth && S.Alert.IsEmpty();
if(HandPlot || (Flightdeck && S.Auto && S.FreightStrip && S.DynamicVisible && S.Alert.IsEmpty() && S.HasBerthPlot''')
    s=patch(s,'S.ModeId==TEXT("arrive"))){','S.ModeId==TEXT("arrive")))){')
    s=patch(s,'Text(34,102,TEXT("进港速度"),','Text(34,102,S.Auto?TEXT("进港速度"):TEXT("航速"),')
    s=patch(s,'if(Turning){',unit('hand_berth.inl').rstrip()+' if(Turning){')
    k='const TCHAR* Phases[]={TEXT("进港"),TEXT("调头"),TEXT("倒泊")};'
    s=patch(s,k,unit('hand_brake.inl')+'\n    '+k)
    s=patch(s,'Text(993,476,S.NextId==TEXT("can_leave")?TEXT("可离座"):S.Next,26,Teal,445,true);',
        'if(S.NextId!=TEXT("can_leave"))Text(993,476,S.Next,26,Teal,445,true);')
    # Outside the surveyed approach or with an alert the compact guidance
    # still carries brake advice. The HUD owns the C key, not a painted label.
    s=patch(s,'else if(!S.Auto)Text(20,197,TEXT("C  ")+S.TravelCaption,27,Sub,205);',
              'else if(!S.Auto&&!Flightdeck)Text(20,197,TEXT("C  ")+S.TravelCaption,27,Sub,205);')
    s=patch(s,'if(S.HasApproachTrend){','if(S.HasApproachTrend&&(!Flightdeck||S.Speed>.05||FMath::Abs(S.ClosingSpeed)>.5)){')
    s=patch(s,"if(S.Approach.Valid){\n                        Text(246,198","if(S.Approach.Valid&&(!Flightdeck||Brake||S.Speed>.05)){\n                        Text(246,198")
    # The pilot and the station use opposite horizontal axes while
    # facing each other. The plan view is station-up. The number uses
    # the same pilot frame as the actual approach aid.
    s=patch(s,'#include "WayfarerFlightGuidance.h"', '#include "WayfarerFlightGuidance.h"\n#include "WayfarerFlight.h"')
    s=patch(s,'if(Plot||!Mode.Contains(Assist))','if(Near||!Mode.Contains(Assist))')
    s=patch(s,'if((Slowing||Brake)&&FMath::Abs(S.Speed)>.05)', 'if(!Plot && S.Auto && (Slowing||Brake)&&FMath::Abs(S.Speed)>.05)')
    s=patch(s,'FMath::Clamp(double(S.BerthDelta.X)*2.2,-86.,86.)',
              '77.*FMath::Clamp(double(S.BerthDelta.X)/FWayfarerFlight::StationLineBand,-1.16,1.16)')
    s=patch(s,'if(Decel)Text(399,105,TEXT("减速")','if(Decel || (!S.Auto && S.ModeId==TEXT("braking") && S.Speed>.05))Text(399,105,TEXT("减速")')
    s=patch(s,'if(S.NextId!=TEXT("can_leave"))Text(993,476,S.Next,26,Teal,445,true);',
              '''if(FMath::Abs(S.BerthDelta.Y)>=.05)
        Text(993,476,FString::Printf(TEXT("%s %.1f m"),S.BerthDelta.Y>0?TEXT("高出"):TEXT("低于"),
            FMath::Abs(S.BerthDelta.Y)),27,Sub,312,true);
    else if(S.NextId!=TEXT("can_leave"))Text(993,476,S.Next,26,Teal,445,true);''')
    if version.startswith('crossing') and int(version[8:])>=159:
        a=s.index('    // Top view. A square-root range scale')
        p=s.index('    for(int I:{-1,1}){',s.index('auto Pose=[&](double Starboard',a))
        b=s.index('    Line(30,447,995,447,Rule,2);',p)
        s=s[:a]+'    if(S.Auto){\n'+s[a:b]+'    }else{\n'+unit('lane_view.inl')+'\n'+s[p:b]+'    }\n'+s[b:]
    write(f,s)
    f='WayfarerClientHUD.cpp'
    s=read(f)
    k='FString ToastText()const{\n        const auto& G=*Runtime->Game;'
    s=patch(s,k,k+'''
        if(G.Seated && !G.External && CompactFlight() && !G.Paused && G.Panel.IsEmpty() &&
           !G.Flight.State.StellarTransfer && !G.Flight.State.InterstellarTransfer &&
           UI.Approach.StationBerth && UI.Approach.Valid && UI.DynamicVisible && UI.HasBerthPlot &&
           UI.Alert.IsEmpty() && UI.ModeId==TEXT("braking") &&
           DisplayToast==WFUI225::Copy(TEXT("notice.braking")))return {};''')
    write(f,s)
    f='WayfarerKestrelDisplayFace.inl'
    s=read(f)
    key='    Text(28,28,S.Quantum||S.Interstellar?TEXT("航线"):TEXT("近程导航"),32,Main,400);'
    s=patch(s,key,'''    if(LocalBerth(S)&&S.DynamicVisible){
'''+unit('berth_compass.inl')+'''
        return Layer;
    }
'''+key)
    a=s.index('Line(37,417,984,417,Rule,2);')
    b=s.index('}else if(S.HasBerthPlot){',a)
    end=s.index('\n}',b)
    s=s[:a]+'''if(S.Docked && !S.Ramp.IsEmpty()){
    Line(37,417,984,417,Rule,2);
    Text(44,467,TEXT("舷梯"),34,Sub,312);Text(970,467,S.Ramp,38,Teal,487,true);
'''+s[end:]
    # During manual flight outside the berth, retain the real waypoint
    # name/range in the footer. Do not put another range above it.
    s=patch(s,'if(!S.Quantum)Text(691,320,S.Distance,26,Sub,301);',
              'if(S.Auto&&!S.Quantum&&!S.Interstellar)Text(691,320,S.Distance,26,Sub,301);')
    a=s.index('const bool ShowOrder=')
    b=s.index('if(!Awake)',a)
    s=s[:a]+'''    const bool ShowOrder=!S.ContractDestination.IsEmpty() &&
        S.ContractDestination!=S.Destination && (!S.Docked || S.ContractDestination!=S.CurrentPort);
'''+s[b:]
    s=patch(s,'if(ShowOrder || PreviewLeg){','if(ShowOrder){')
    s=patch(s,'ShowOrder?TEXT("交付地"):TEXT("预选航段")','TEXT("交付地")')
    s=patch(s,'ShowOrder?S.ContractDestination:S.Destination','S.ContractDestination')
    write(f,s)
