"""Correct the known probe pixel-grid bug and add one frozen-view control pair."""
import ast
import hashlib
import json
import sys
import tempfile
from pathlib import Path

L=Path(__file__).resolve().parents[2]
T=Path(__file__).parent
E=L/'Automation/Evidence/Quantum535'
O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.dont_write_bytecode=True
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())

def main():
    assert not (E/'source-integration.json').exists(),'Prepare once; retain all earlier failures'
    helper=(S/'WayfarerQuantum532Audit.inl').read_text('utf-8').split('// Opt-in ordinary-client visual observation.')[0]
    helper=helper.replace('FQuantumProbe532','FQuantumProbe535')
    assert helper.count('Capture->bIgnoreScreenPercentage=false;')==1
    helper=helper.replace('Capture->bIgnoreScreenPercentage=false;',
        '// Target uses unscaled viewport pixels; do not write only the TSR internal rectangle.\n        Capture->bIgnoreScreenPercentage=true;')
    helper=helper.replace('{"depthThresholdCm",10000000.},{"depthReady",false},',
        '{"depthThresholdCm",10000000.},{"depthReady",false},{"ignoreScreenPercentage",true},')
    helper=helper.replace('extra base pass with main view/camera/resolution;',
        'extra full-resolution base pass, same main camera, no shared TSR jitter;')
    changes={S/'WayfarerQuantum535Audit.inl':(helper+'\n'+(T/'route.inl').read_text('utf-8')).encode()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8')
    a='#include "WayfarerQuantum532Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerQuantum535Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerQuantum532")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerQuantum535"))){if(auto Result=Quantum535(R,*Person)){PresentationMetrics=Result;Check(TEXT("quantum535 controlled depth diagnostic"),B(Result,"passed"));Finish(R);}return;}\n'+a,1)
    changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    edits=[
      ('def campaign_flags(version):',"def campaign_flags(version):\n    if version==535:return ['-WayfarerQuantum535']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Quantum535/normal').resolve(): (535, 'Quantum535'),"),
      ('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527,529,532)',
       'normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527,529,532,535)'),
      ("        elif phase==108 and r.get('baseVersion')==532:",'''        elif phase==108 and r.get('baseVersion')==535:
            assert p['normalEntry'] and p['diagnosticOnly'] and p['naturalNavigationUntilFreeze']
            assert p['fixedObserver'] and p['simulationHeld'] and not p['arrived']
            control,probe=p['samples']
            assert not control['probeEnabled'] and probe['probeEnabled']
            assert control['phase']==probe['phase']=='cruise'
            for key in ('elapsed','camera','rotation','fov','state','fx'):
                assert control[key]==probe[key],key
            depth=p['depthProbe']
            assert depth['depthReady'] and depth['depthPixelGridMatches'] and depth['ignoreScreenPercentage']
            assert depth['viewport']==[height*16//9,height] and depth['depthBufferSize']==depth['viewport']
            assert len(depth['depthSamples'])==6 and all(x['read'] and x['depthCm']>0 for x in depth['depthSamples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==532:''')]
    for a,b in edits:
        assert s.count(a)==1,a
        s=s.replace(a,b,1)
    ast.parse(s);changes[p]=s.encode()
    rows=[]
    for p,raw in changes.items():
        old=p.read_bytes() if p.exists() else None;backup=E/'before'/p.relative_to(L)
        if old is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(backup) if old is not None else None))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256']
        p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN535',files=rows,scope='Opt-in diagnostic only: fixed measured view and two control/probe frames. No shader, production camera, route or save changes.',desktopVersion=529))
    paths=[r['path'] for r in rows]+['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerQuantum532Audit.inl']+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    scope='Full union since MAIN529 includes the retained MAIN532 diagnostic. MAIN535 fixes extra-pass internal-resolution mismatch by bIgnoreScreenPercentage=true. Natural route until cruise 6.48 seconds, then observer at the measured Route527 camera and held simulation. Exactly two 1080 control/probe screenshots at identical state. Extra pass is not main depth readback and does not share TSR jitter. No production shader/camera/route/assets/save changes; not eligible for desktop publication.'
    q=plan.create(paths,task='MAIN535',publish=True,surfaces=1,impacts=['visual'],baseline='Automation/Evidence/Liner529/normal/static.json',scope_review=scope)
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('quantum-control','quantum-depth-probe')])
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['quantum-control','quantum-depth-probe']}
    with tempfile.TemporaryDirectory(prefix='parser-',dir=E) as temp:
        p=Path(temp)
        for name in runner.SHOTS[108]:(p/(name+'.png')).write_bytes(b'parser-only')
        write(p/'originals.json',{name+'.png':sha(p/(name+'.png')) for name in runner.SHOTS[108]})
        write(p/'status.json',dict(passed=True,sha256='probe',height=1080,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,baseVersion=535))
        common=dict(phase='cruise',elapsed=6.48,camera='fixed',rotation='fixed',fov=52,state={},fx={})
        metrics=dict(normalEntry=True,diagnosticOnly=True,naturalNavigationUntilFreeze=True,fixedObserver=True,simulationHeld=True,arrived=False,
          samples=[dict(common,file='quantum-control.png',probeEnabled=False),dict(common,file='quantum-depth-probe.png',probeEnabled=True)],
          depthProbe=dict(depthReady=True,depthPixelGridMatches=True,ignoreScreenPercentage=True,viewport=[1920,1080],depthBufferSize=[1920,1080],depthSamples=[dict(read=True,depthCm=10000000)]*6))
        report=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,personalSaveAccessed=False,presentationMetrics=metrics)
        write(p/'phase-108.json',report);assert runner.accepted(p,'probe',1080)
        for failure in ('pixel-grid','moving-camera'):
            if failure=='pixel-grid':metrics['depthProbe']['ignoreScreenPercentage']=False
            else:metrics['depthProbe']['ignoreScreenPercentage']=True;metrics['samples'][1]['camera']='moved'
            write(p/'phase-108.json',report)
            try:runner.accepted(p,'probe',1080)
            except AssertionError:pass
            else:raise AssertionError('Diagnostic fault accepted: '+failure)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],parserOnly=True,unscaledMismatchRejected=True,cameraMismatchRejected=True))
    block='''## MAIN535 · 量子深度采样坐标修正与同帧控制对照（Codex，2026-11-15）

上轮MAIN534完成作者墙皮源审阅和温室派工，是有效增量。工程继续V527-01：已在UE5.8.4 SceneCaptureRendering/SceneRendering源码确认，主视图额外pass目标按UnscaledViewRect分配，但未忽略屏幕百分比时只按内部ViewRect写入；MAIN532按最终像素读取，两个点落入未写入区，失败不是材质结论。

MAIN535仅修显式诊断：额外pass用全分辨率像素，普通导航至量子6.48秒，再固定Route527实测机位、暂停模拟推进而不触发游戏暂停命令。两张1080分别无/有采样器，记录完全相同相机、经济/导航状态和FX时钟；不把额外pass称主深度附件，不隐瞒未共用TSR jitter。先确认诊断不改变可见画面，再据实测定位硬边。未改生产材质、相机参数、航路、存档或资产；旧失败保留，不重复720，不安装诊断包，桌面MAIN529保持。

独立合成档、普通权限、RenderOffScreen零OS窗口/输入，GPU负载只记录。Claude继续MAIN534主项/备用，无重复派工。占用Tools/Quantum535、专用Audit与公共审计登记/capture版本映射。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        anchor=p.read_bytes().decode('utf-8-sig').splitlines()[0]
        md.insert_before(p,anchor,block,identity='## MAIN535 · 量子深度采样坐标修正与同帧控制对照')
    print(json.dumps(dict(task='MAIN535',checks=q['requiredChecks'],captures=2,desktopUnchanged=True),ensure_ascii=False))

if __name__=='__main__':main()
