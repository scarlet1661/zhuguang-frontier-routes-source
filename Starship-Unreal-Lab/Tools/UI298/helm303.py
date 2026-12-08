"""Measure manual approach correction from the same normal save as MAIN301, without graphics."""
import sys
from pathlib import Path

if __name__=='__main__' and sys.argv[1:]:
    import ctypes
    import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=release.E/'Helm303/r2/normal'
    release.DEST=release.LAB/'Builds/Wayfarer-Preview-303-r2'
    if sys.argv[1:]==['build']:
        release.build(303,desktop_candidate=False)
    elif len(sys.argv)==2 and sys.argv[1] in ('yaw720','yaw1080','overspeed720','overspeed1080','flow'):
        release.smoke(sys.argv[1])
    else:
        raise SystemExit('helm303.py [build | yaw720 | yaw1080 | overspeed720 | overspeed1080 | flow]')
    raise SystemExit(0)

import helm301 as previous
guards=previous.guards
HERE=previous.HERE
trade=previous.trade
OUT=trade.E/'Helm303'
WIDGET=previous.WIDGET
SOURCES=previous.SOURCES+('Private/WayfarerApproach303.h',)
CAPTURE=False
CAPTURE_REASON='The matching packaged client produces the real pictures.'
BUILD_WAIT=600

def instrument(hud,sales):
    hud,_=guards.instrument(hud,sales)
    prefix=sales.split('    if(!Fixture(TEXT("widget")))return {};')[0]
    return '#include "WayfarerApproach303.h"\n'+hud,prefix+r'''
    List Frames;
    for(bool Fast:{false,true}){
        if(!Fixture(Fast?TEXT("fast303"):TEXT("turn303")))return {};
        auto& G=*R.Game;G.SetPresentationView(false,true);G.Session.SmoothFlightCandidate=true;
        WFApproach303::FRun Run;Run.Overspeed=Fast;
        for(int Index=0;Index<Run.Count();++Index){
            const bool FramePassed=Run.Advance(G,Index,[&](FVector3f Input){for(int J=0;J<2;++J)G.TickNavigation(.02f,true,Input);},
                [&](){return G.Travel();},[&](){G.Stop();return true;});
            auto Row=Run.Snapshot(G,Index);Set(Row,"case",Fast?"overspeed":"offset");
            UE_LOG(LogTemp,Display,TEXT("MAIN303 %s %s"),FramePassed?TEXT("OK"):TEXT("FAILED"),*Json(Row));
            if(!FramePassed)return {};
            Frames.Add(V(Row).Data);
        }
    }
    return Make({{"passed",true},{"receipts",Frames},{"readOnlyProjection",true}});
}
'''

if __name__=='__main__':
    import ctypes
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('helm303')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
