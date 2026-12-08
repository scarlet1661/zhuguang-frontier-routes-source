"""Apply the previously reviewed bounded probe; no gameplay or asset changes."""
import ast
import hashlib
import json
import sys
import tempfile
from pathlib import Path

L=Path(__file__).resolve().parents[2]
T=Path(__file__).parent
E=L/'Automation/Evidence/Quantum532'
O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())

def main():
    assert not (E/'source-integration.json').exists(),'Prepare once; retain failure history'
    source=(S/'WayfarerRoute527Audit.inl').read_text('utf-8')
    replacements=[
      ('Map Route527(', 'Map Quantum532('),
      ('static int Group=0,View=0;','static FQuantumProbe532 Probe;static bool ProbePending=false;\n static int Group=1,View=1;'),
      ('  {"samples",Images},','  {"diagnosticOnly",true},{"depthProbe",Probe.Record},\n  {"samples",Images},'),
      (' if(!ActionsDone){',''' if(ProbePending){
  if(!Probe.Finish())return {};
  ProbePending=false;
  if(!B(Probe.Record,"depthReady"))return Fail(TEXT("quantum532 native depth capture must be available"));
 }
 if(!ActionsDone){'''),
      ('  const bool Ready=S0.Phase==Wanted&&(Group!=2||S0.PhaseProgress>=.5);','  const bool Ready=S0.Phase==Wanted&&S0.PhaseProgress>=.065;'),
      ('  Armed=true;View=0;SetView(false);PreviousFlow=-1;return {};','  Armed=true;View=1;SetView(true);PreviousFlow=-1;return {};'),
      ('  ShotPath=Directory/(Name+TEXT(".png"));','  Probe.Begin(R,Pilot,*HUD);ProbePending=true;\n  ShotPath=Directory/(Name+TEXT(".png"));'),
      (' Pending=false;\n if(View==0)',' Pending=false;return End(true);\n if(View==0)')]
    for a,b in replacements:
        assert source.count(a)==1,a
        source=source.replace(a,b,1)
    source=source[:source.index(' if(View==0)',source.index('Pending=false;return End(true);'))]+'\n}\n'
    source=source.replace('route527','quantum532')
    helper=(L/'Tools/Quantum529/diagnostics.inl').read_text('utf-8').replace('FQuantumProbe529','FQuantumProbe532')
    anchor='        Record=Make({{"viewport",Array({Width,Height})},{"cameraCm",Vec(Eye)},'
    assert helper.count(anchor)==1
    helper=helper.replace(anchor,anchor+'\n            {"vesselRoot",Transform(R.VesselPlayerRoot->GetComponentTransform())},',1)
    changes={S/'WayfarerQuantum532Audit.inl':(helper+'\n'+source).encode()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8')
    for header in ('Components/SceneCaptureComponent2D.h','Engine/TextureRenderTarget2D.h','TextureResource.h','UObject/StrongObjectPtr.h','WayfarerWorldReference.h','WayfarerPlanetTerrain.h'):
        line='#include "'+header+'"'
        if line not in s:s=line+'\n'+s
    a='#include "WayfarerLiner529Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerQuantum532Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerLiner529")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerQuantum532"))){if(auto Result=Quantum532(R,*Person)){PresentationMetrics=Result;Check(TEXT("quantum532 bounded native depth diagnostic"),B(Result,"passed"));Finish(R);}return;}\n'+a,1)
    changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    replacements=[
      ('def campaign_flags(version):',"def campaign_flags(version):\n    if version==532:return ['-WayfarerQuantum532']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Quantum532/normal').resolve(): (532, 'Quantum532'),"),
      ('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527,529)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527,529,532)'),
      ("        elif phase==108 and r.get('baseVersion')==529:","""        elif phase==108 and r.get('baseVersion')==532:
            assert p['normalEntry'] and p['naturalTime'] and p['diagnosticOnly']
            assert len(p['samples'])==1 and p['samples'][0]['phase']=='cruise' and p['samples'][0]['external']
            depth=p['depthProbe']
            assert depth['depthReady'] and depth['depthPixelGridMatches']
            assert depth['viewport']==[height*16//9,height] and depth['depthBufferSize']==depth['viewport']
            assert len(depth['depthSamples'])==6 and all(x['read'] and x['depthCm']>0 for x in depth['depthSamples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==529:""")]
    for a,b in replacements:
        assert s.count(a)==1,a
        s=s.replace(a,b,1)
    ast.parse(s);changes[p]=s.encode()
    rows=[]
    for p,raw in changes.items():
        old=p.read_bytes() if p.exists() else None;b=E/'before'/p.relative_to(L)
        if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(b) if old is not None else None))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN532',files=rows,scope='Opt-in one-frame depth/transform observer. No production shader/camera/route/save changes.',desktopVersion=529))
    paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]
    scope='One 1080 ordinary quantum exterior diagnostic using natural navigation. Adds opt-in transient RGBA32F extra base pass and actual transforms/masks, six depth samples. No material/camera tuning/gameplay change. Only one screenshot; no 720 or publishing this diagnostic build. Extra pass is not exact main-view attachment readback; threshold equality remains inconclusive.'
    q=plan.create(paths,task='MAIN532',publish=True,surfaces=1,baseline='Automation/Evidence/Liner529/normal/static.json',scope_review=scope)
    assert not q['fullRegression'] and q['captureBudget']=={'720':1,'1080':1}
    write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=1080,state='quantum-exterior')])
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['quantum-exterior']}
    with tempfile.TemporaryDirectory(prefix='parser-',dir=E) as temp:
        p=Path(temp);(p/'quantum-exterior.png').write_bytes(b'parser-only')
        write(p/'originals.json',{'quantum-exterior.png':sha(p/'quantum-exterior.png')})
        write(p/'status.json',dict(passed=True,sha256='probe',height=1080,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,baseVersion=532))
        metrics=dict(normalEntry=True,naturalTime=True,diagnosticOnly=True,samples=[dict(file='quantum-exterior.png',phase='cruise',external=True)],depthProbe=dict(depthReady=True,depthPixelGridMatches=True,viewport=[1920,1080],depthBufferSize=[1920,1080],depthSamples=[dict(read=True,depthCm=10000000)]*6))
        report=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,personalSaveAccessed=False,presentationMetrics=metrics)
        write(p/'phase-108.json',report);assert runner.accepted(p,'probe',1080)
        metrics['depthProbe']['depthReady']=False;write(p/'phase-108.json',report)
        try:runner.accepted(p,'probe',1080)
        except AssertionError:pass
        else:raise AssertionError('Missing depth must not be accepted')
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],parserOnly=True,missingDepthRejected=True))
    block='''## MAIN532 · 量子外视硬边原生诊断（Codex，2026-11-15）

上轮MAIN531已纠正麦穗现装来源并派工，完整长期目标继续。工程恢复量子硬边调查：将MAIN529准备稿按修复后的UE5.8.4头文件核对后接入显式审计，只采一张1080普通量子外视，附实际FX/背景/船根变换、HUD矩形和6个RGBA32F深度采样。深度来自同主视图的额外base pass，不冒称主深度附件直接读取；阈值相等不能单独判根因。

复用MAIN529资产、独立C03档和受保护后台封包/RenderOffScreen入口。只增加诊断，未改量子材质、相机、航路或存档，不重验内衬/灯光、不补重复720、不安装诊断包；桌面MAIN529保持。占用Tools/Quantum532、专用Audit、审计登记及现有capture版本映射。Claude继续MAIN531主项/备用，无新派工。完成采样后按实际证据决定最小修法。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN531 · 麦穗现装源纠正与可见表面派工',block,identity='## MAIN532 · 量子外视硬边原生诊断')
    print(json.dumps(dict(task='MAIN532',checks=q['requiredChecks'],captures=1,desktopUnchanged=True),ensure_ascii=False))

if __name__=='__main__':main()
