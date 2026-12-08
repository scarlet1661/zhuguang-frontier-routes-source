from pathlib import Path
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def change(p,a,b):
 s=p.read_text('utf8');assert s.count(a)==1,(str(p),a[:70]);p.write_text(s.replace(a,b),'utf8')
v=(LAB/'Tools/Review385/verify.py').read_text('utf8').replace('Review385/native-client','Review386/native-client').replace("Path('native385')","Path('native386')")
v=v.replace("(HERE/'CameraNative.inl').read_text('utf8')","(HERE.parent/'Review385/CameraNative.inl').read_text('utf8')+'\\n'+(HERE/'PatrolNative.inl').read_text('utf8')")
v=v.replace("hud='#include", "hud='#include \"WayfarerFlightVisuals.h\"\\n'+hud\n hud='#include")
v=v.replace("r=guards.validate_native(report);c=report['stability']['camera385'];assert c['passed'],c", "r=guards.validate_native(report);c=report['stability']['camera385'];assert c['passed'],c\n p=report['stability']['patrol386'];assert p['passed'],p")
v=v.replace('return dict(r,camera385=c)','return dict(r,camera385=c,patrol386=p)')
(HERE/'verify.py').write_text(v,'utf8')
# The ordinary production capture also verifies real-time material pulsing.
p=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPractice385Audit.inl'
change(p,'static List Samples;','static List Samples, PulseSamples;\n    static bool PulseDone=false;static double PulseTime=0,LastWall=0;static int Dark=0,Lit=0;')
change(p,'{"normalSessionUnchanged",SessionBefore', '{"realTimePulse",PulseSamples},{"pulsePassed",PulseDone&&Dark>5&&Lit>5},{"normalSessionUnchanged",SessionBefore')
change(p,'if(Step==9){','if(Step==9){') if False else None
# Insert between the approach capture and pause. Run actual dt for 2.5s; no clocks manually overwritten.
marker='    if(Step==9){'
addition='''    if(Step==3&&!PulseDone){
        if(LastWall==0){LastWall=FPlatformTime::Seconds();return {};}
        const double Now=FPlatformTime::Seconds();const float Delta=FMath::Min(.1,Now-LastWall);LastWall=Now;
        R.Simulate(Delta);PulseTime+=Delta;
        const auto& Practice=R.PursuitPractice.GetValue();const double Expected=WFFlightVisuals::PatrolGain(WFFlightVisuals::EPatrolCue::Approaching,Practice.Elapsed);
        auto Markers=A(R.FlightVisuals->Inspect(),"markers");int Count=0;
        for(auto Value:Markers){auto Row=Value->AsObject();if(!S(Row,"id").StartsWith(TEXT("range/patrol/")))continue;
            if(!FMath::IsNearlyEqual(N(Row,"intensity"),Expected,.001))return Fail(TEXT("native patrol pulse stays synchronized"));++Count;}
        if(Count!=3)return Fail(TEXT("three native patrol markers during continuous pulse"));
        Expected==0?++Dark:++Lit;
        PulseSamples.Add(V(Make({{"wallElapsed",PulseTime},{"clock",Practice.Elapsed},{"intensity",Expected},{"count",Count}})).Data);
        if(PulseTime>=2.5){PulseDone=true;if(Dark<=5||Lit<=5)return Fail(TEXT("continuous normal-time dark and bright intervals"));}
        return {};
    }
'''
change(p,marker,addition+marker)
publish=(LAB/'Tools/Review385/publish.py').read_text('utf8').replace('Review385','Review386').replace('385','386').replace("terminal-r2","terminal")
publish=publish.replace('Review384/normal/installed.json','Review385/normal/installed.json').replace('client.install(384,386)','client.install(385,386)')
publish=publish.replace("assert metrics['passed'] and metrics['normalSessionUnchanged']","assert metrics['passed'] and metrics['normalSessionUnchanged'] and metrics['pulsePassed']")
(HERE/'publish.py').write_text(publish,'utf8')
desktop=(LAB/'Tools/Review385/desktop.ps1').read_text('utf8').replace('Review385','Review386').replace('385','386').replace('Review384','Review385')
(HERE/'desktop.ps1').write_text(desktop,'utf8')
p=LAB/'Tools/Session370/capture.py'
change(p,"(LAB/'Automation/Evidence/Review385/normal').resolve(): (385, 'Review385'),","(LAB/'Automation/Evidence/Review385/normal').resolve(): (385, 'Review385'),\n            (LAB/'Automation/Evidence/Review386/normal').resolve(): (386, 'Review386'),")
change(p,'{111} if normal_version==385','{111} if normal_version in (385,386)')
p=LAB/'Tools/Workflow/gpu_queue.py'
change(p,'CLIENT_LANES={',"CLIENT_LANES={\n    'patrol386':(386,EV/'Review386/normal','../Review386/publish.py','terminal',[111]),\n    'flight386':(386,EV/'Review386/normal','../Review386/publish.py','flight',[28,29]),\n    'freight386':(386,EV/'Review386/normal','../Review386/publish.py','flow',[0,1,2,3]),")
print('CPU/ordinary Shipping checks ready')
