import ast,hashlib,json,sys,tempfile
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Route527';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
 assert not (E/'source-integration.json').exists(),'Prepare once; preserve an incomplete run for diagnosis'
 changes={S/'WayfarerRoute527Audit.inl':(T/'observe.inl').read_bytes()}
 p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerCabin526Audit.inl"';assert s.count(a)==1
 s=s.replace(a,a+'\n#include "WayfarerRoute527Audit.inl"',1)
 a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabin526")))';assert s.count(a)==1
 s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRoute527"))){if(auto Result=Route527(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 voyage visual baseline"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
 p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
 replacements=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==527:return ['-WayfarerRoute527']"),
 ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Route527/normal').resolve(): (527, 'Route527'),"),
 ('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527)'),
 ("        elif phase==108 and r.get('baseVersion')==526:","""        elif phase==108 and r.get('baseVersion')==527:
            assert p['normalEntry'] and p['naturalTime'] and p['arrived']
            assert p['routeOrigin']=='haven' and p['routeDestination']=='meadow'
            assert len(p['samples'])==6
            assert [x['phase'] for x in p['samples']]==['orbital_depart']*2+['cruise']*2+['orbital_arrive']*2
            assert [x['external'] for x in p['samples']]==[False,True]*3
            assert all(x['fx']['fxVisible']>0 for x in p['samples'][2:4])
            previous=None
        elif phase==108 and r.get('baseVersion')==526:""")]
 for a,b in replacements:assert s.count(a)==1;s=s.replace(a,b,1)
 ast.parse(s);changes[p]=s.encode();rows=[]
 for p,raw in changes.items():
  old=p.read_bytes() if p.exists() else None;b=E/'before'/p.relative_to(L)
  if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
  rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(b) if old is not None else None))
 for row in rows:
  p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
 write(E/'source-integration.json',dict(task='MAIN527',files=rows,scope='Opt-in visual observer only; production route, camera, UI, assets and gameplay unchanged',desktopVersion=526))
 paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
 scope='Read existing C03 haven-to-meadow voyage using natural frame deltas and real seat/external views. Six phase/view captures per resolution; no new gameplay, transactions, assets, camera tuning, lighting or navigation logic. Ordinary observer is opt-in only; this build is a visual baseline, not a player update.'
 q=plan.create(paths,task='MAIN527',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Cabin526/normal-r3/static.json',scope_review=scope);assert not q['fullRegression']
 write(O/'acceptance-plan.json',q);names=[f'{phase}-{view}' for phase in ('depart','quantum','approach') for view in ('cockpit','exterior')]
 write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in names])
 for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True,scope='Python syntax and exact observer registration; not runtime verification'))
 from Session370 import capture as runner
 runner.SHOTS={108:names}
 with tempfile.TemporaryDirectory(prefix='parser-',dir=E) as tmp:
  p=Path(tmp);samples=[dict(file=n+'.png',phase=phase,external=v,fx=dict(fxVisible=2)) for n,phase,v in zip(names,['orbital_depart']*2+['cruise']*2+['orbital_arrive']*2,[False,True]*3)]
  for x in samples:(p/x['file']).write_bytes(b'parser-only')
  write(p/'originals.json',{x['file']:sha(p/x['file']) for x in samples})
  write(p/'status.json',dict(passed=True,sha256='probe',height=1080,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,baseVersion=527))
  r=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,personalSaveAccessed=False,presentationMetrics=dict(normalEntry=True,naturalTime=True,arrived=True,routeOrigin='haven',routeDestination='meadow',samples=samples))
  write(p/'phase-108.json',r);assert runner.accepted(p,'probe',1080)
  r['presentationMetrics']['arrived']=False;write(p/'phase-108.json',r)
  try:runner.accepted(p,'probe',1080)
  except AssertionError:pass
  else:raise AssertionError('Incomplete voyage must not be accepted')
 write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],parserOnly=True,incompleteVoyageRejected=True))
 block='''## MAIN527 · 现装雪鸮航线视觉基线（Codex，2026-11-14）

上轮MAIN526三灯配光已经普通两档实拍并安装，是有效增量。本轮Claude的P26 source已出现、未冻结，主项和备用不变，不重复派工；工程独立补当前雪鸮“启明港→麦穗站”画面衔接依据。旧航行证据未覆盖当前整船材质、舱内灯光与量子组合。

只新增显式审计入口，使用已有独立合成档、实际入座与切视角、真实帧时长推进；每档离港/量子/进近×驾驶座/外视共6图，优先1080确认后再决定必要720。记录相位、出力/量子可见与流动、机位及到站，不重跑交易、维修或已过调光，不改航行玩法/相机参数/资产。普通候选只是调查基线，不自动替换已验桌面MAIN526。无OS窗口/输入、存档/Unity/冻结包不动。占用Tools/Route527、专用Audit及公共审计登记。

'''
 for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN526 · 驾驶区最终配光与机头内衬收口',block,identity='## MAIN527 · 现装雪鸮航线视觉基线')
 print(json.dumps(dict(task='MAIN527',checks=q['requiredChecks'],captures=len(names)*2,ordinaryBaselineOnly=True),ensure_ascii=False))
if __name__=='__main__':main()
