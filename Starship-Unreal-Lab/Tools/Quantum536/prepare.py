"""Keep the controlled probe's celestial presentation aligned with its frozen view."""
import ast
import hashlib
import json
import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]
T=Path(__file__).parent
E=L/'Automation/Evidence/Quantum536'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.dont_write_bytecode=True
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    src=(S/'WayfarerQuantum535Audit.inl').read_text('utf-8').replace('535','536')
    anchor=' if(++WarmFrames<60)return {};'
    assert src.count(anchor)==1
    src=src.replace(anchor,''' // The camera manager updates after the audit tick. Once the observer is
 // fixed, refresh only presentation at zero delta; never advance the campaign.
 R.FlightVisuals->Update(R,0);
 if(++WarmFrames<60)return {};
 FVector MainEye;FRotator MainRot;PC->GetPlayerViewPoint(MainEye,MainRot);
 if(!MainEye.Equals(Pilot.Camera->GetComponentLocation(),.01)||
    !MainRot.Equals(Pilot.Camera->GetComponentRotation(),.001))
     return Fail(TEXT("quantum536 main camera matches controlled observer"));
 bool BackgroundAligned=false;
 for(TActorIterator<AWayfarerWorldReference> It(R.GetWorld());It;++It){
     const double Depth=FMath::Clamp(N(It->Inspect(),"renderBackgroundCm"),1.e7,1.e11);
     const FVector Expected=MainEye+MainRot.Vector()*Depth;
     BackgroundAligned=It->GetActorLocation().Equals(Expected,1.);
 }
 if(!BackgroundAligned)return Fail(TEXT("quantum536 celestial proxy follows main camera"));''',1)
    src=src.replace('{"probeEnabled",Index==1},{"state",Clone(G.Session.Data())}',
                    '{"probeEnabled",Index==1},{"presentationAligned",BackgroundAligned},{"state",Clone(G.Session.Data())}')
    changes={S/'WayfarerQuantum536Audit.inl':src.encode()}
    p=S/'WayfarerPackageAudit.cpp';src=p.read_text('utf-8')
    anchor='#include "WayfarerQuantum535Audit.inl"';assert src.count(anchor)==1
    src=src.replace(anchor,anchor+'\n#include "WayfarerQuantum536Audit.inl"',1)
    anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerQuantum535")))'
    assert src.count(anchor)==1
    src=src.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerQuantum536"))){if(auto Result=Quantum536(R,*Person)){PresentationMetrics=Result;Check(TEXT("quantum536 aligned controlled depth diagnostic"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
    changes[p]=src.encode()
    p=L/'Tools/Session370/capture.py';src=p.read_text('utf-8')
    edits=[
     ('def campaign_flags(version):',"def campaign_flags(version):\n    if version==536:return ['-WayfarerQuantum536']"),
     ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Quantum536/normal').resolve(): (536, 'Quantum536'),"),
     ('526,527,529,532,535)','526,527,529,532,535,536)'),
     ("elif phase==108 and r.get('baseVersion')==535:","elif phase==108 and r.get('baseVersion') in (535,536):"),
     ("            control,probe=p['samples']", "            control,probe=p['samples']\n            if r.get('baseVersion')==536: assert control['presentationAligned'] and probe['presentationAligned']")]
    for a,b in edits:
        assert src.count(a)==1,a
        src=src.replace(a,b,1)
    ast.parse(src);changes[p]=src.encode()
    rows=[]
    for p,raw in changes.items():
        old=p.read_bytes() if p.exists() else None;b=E/'before'/p.relative_to(L)
        if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(b) if old is not None else None))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256']
        p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN536',files=rows,scope='Only opt-in diagnostic refresh at zero delta; assert main camera and celestial proxy agree. No production behavior or assets changed.'))
    paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    q=plan.create(paths,task='MAIN536',publish=True,surfaces=1,impacts=['visual'],baseline='Automation/Evidence/Quantum535/normal/static.json',scope_review='Opt-in diagnostic only. MAIN535 full-grid samples were valid but celestial presentation remained aligned with the pre-freeze seated camera. Refresh visual presentation at zero delta after camera update and require alignment. Retain MAIN535 failure; no repeat 720. Two control/probe images per resolution, 1080 first. No desktop installation.')
    write(E/'normal/acceptance-plan.json',q)
    write(E/'normal/capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('quantum-control','quantum-depth-probe')])
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(E/'normal/workflow-tests.json',dict(passed=True,syntax=True,inputHashes=q['inputs']))
    block='''## MAIN536 · 固定机位的背景同步修正（Codex，2026-11-15）

MAIN535普通1080对照与全分辨率深度读回完成，未写入区问题已消除；无/有采样器平均差0.091/255、99分位1/255。但冻结模拟后背景仍留在切换前驾驶座方向，两个画面都未复现原天体，不能用于硬边根因结论，取消其720重复。原图/失败说明保留Quantum535。

MAIN536只修显式诊断：固定相机后以零Delta刷新FlightVisuals，验证PlayerCameraManager与固定眼点相同、天体背景位置等于该眼点加视轴×背景深度；不推进模拟/FX时钟，不改生产相机/材质/航路/存档。1080有效后才补720。桌面MAIN529保持，Claude MAIN534温室主项源已开工但未交冻结候选，无重复派工。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,p.read_bytes().decode('utf-8-sig').splitlines()[0],block,identity='## MAIN536 · 固定机位的背景同步修正')
    print(q['requiredChecks'])
if __name__=='__main__':main()
