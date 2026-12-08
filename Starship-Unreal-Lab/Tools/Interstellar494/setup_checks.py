"""Fixed regression harness and scoped ordinary-client release inputs."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Interstellar494'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def main():
    assert not (E/'audit-integration.json').exists()
    changes={S/'Private/WayfarerLoading494Audit.inl':(T/'loading.inl').read_bytes()}
    p=S/'Private/WayfarerPackageAudit.cpp';t=p.read_text('utf-8-sig')
    t=t.replace('#include "WayfarerCabin483Audit.inl"','#include "WayfarerCabin483Audit.inl"\n#include "WayfarerLoading494Audit.inl"',1)
    anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabin483")))';assert t.count(anchor)==1
    t=t.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDisplay494"))){if(auto Result=Loading494(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary installed loading deck"),B(Result,"passed"));Finish(R);}return;}\n'+anchor)
    anchor='||Phase==125||(Phase==127';assert t.count(anchor)==2
    t=t.replace(anchor,'||Phase==125||(Phase==126&&FParse::Param(Cmd,TEXT("WayfarerDisplay494"))&&!IFileManager::Get().FileExists(*Store->Path()))||(Phase==127')
    changes[p]=t.encode()
    p=S/'Private/WayfarerInterstellar492Audit.inl';t=p.read_text('utf-8-sig')
    anchor='            Recovery=Handoff=true;Capture(TEXT("interstellar-quantum"),11);return {};'
    assert t.count(anchor)==1
    t=t.replace(anchor,'''            const auto UI=WFUI225::Read(G);const auto Space=WFFlightSpace::Read(G);
            if(UI.Mode!=TEXT("跨星系跃迁")||UI.Eta<0||!Space.QuantumPassesMatter||HUD->ClickAuditButton(TEXT("stop")))return Fail(TEXT("crossing readout and unavailable X follow real state"));
            Recovery=Handoff=true;Capture(TEXT("interstellar-quantum"),11);return {};''')
    anchor='        Control();Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;';assert t.count(anchor)==1
    t=t.replace(anchor,'        if(G.Flight.Destination!=TEXT("silent_relay"))return Fail(TEXT("industrial default return points at reachable relay"));\n'+anchor)
    changes[p]=t.encode()
    p=L/'Tools/Session370/capture.py';t=p.read_text('utf-8')
    t=t.replace('def campaign_flags(version):',"def campaign_flags(version):\n    if version == 494:\n        return ['-WayfarerInterstellar492','-WayfarerDisplay494']",1)
    t=t.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Interstellar494/normal').resolve(): (494, 'Interstellar494'),",1)
    anchor='        assert SHOTS.keys()==';assert t.count(anchor)==1
    t=t.replace(anchor,"        if normal_version==494: expected_terminal='terminal-lift' if SHOTS.keys()=={108} else 'terminal'\n"+anchor,1)
    t=t.replace('({108} if normal_version in (479,480,483)',"(SHOTS.keys() if normal_version==494 and SHOTS.keys() in ({108},{126,127},{125,126,127}) else {108} if normal_version in (479,480,483)",1)
    changes[p]=t.encode()
    rows=[]
    for p,data in changes.items():
        back=E/'production-before'/p.relative_to(L);assert not back.exists()
        old=p.read_bytes() if p.exists() else None
        if old is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(back) if old is not None else None))
    for r in rows:
        p=L/r['path'];p.write_bytes(changes[p]);r['afterSHA256']=sha(p)
    write(E/'audit-integration.json',dict(files=rows))
    # Keep the established guarded native host runner, replace only its probes.
    t=(L/'Tools/Interstellar491/verify.py').read_text('utf8').replace('Interstellar491','Interstellar494').replace('MAIN491','MAIN494').replace('WF491','WF494')
    (T/'verify.py').write_bytes(t.encode())
    t=(L/'Tools/Interstellar491/probes.cpp').read_text('utf8')
    t=t[:t.index('    FRun F(Root/TEXT("save_scene"));')]+(T/'native-body.inl').read_text('utf8')
    t='#include "WayfarerFlightGuidance.h"\n#include "WayfarerInterface225.h"\n'+t
    t=t.replace('MAIN491','MAIN494').replace('WF491','WF494').replace('SCENE491','DISPLAY494')
    (T/'probes.cpp').write_bytes(t.encode())
    write(T/'baseline.json',{r['path'].removeprefix('Plugins/WayfarerRuntime/Source/WayfarerRuntime/'):r['afterSHA256'] for r in read(E/'source-integration.json')['files'] if r['path'].endswith(('.cpp','.inl'))})
    t=(L/'Tools/Interstellar492/release.py').read_text('utf8').replace('492','494');(T/'release.py').write_bytes(t.encode())
    # 720p manufacturing was already actually exercised by 492. Resume its durable checkpoint.
    old=L/'Automation/Evidence/Interstellar492/terminal/shipping/720/phase-125.json'
    r=read(old);assert r['passed'] and r['presentationMetrics']['passed']
    write(E/'outbound-seed.json',r['presentationMetrics']['finalState'])
    write(E/'seed-origin.json',dict(path=str(old),sha256=sha(old),seedSHA256=sha(E/'outbound-seed.json')))
    print('Bound display/native checks; 720 resumes existing checkpoint, 1080 completes previously unrun UI family.')

if __name__=='__main__':main()
