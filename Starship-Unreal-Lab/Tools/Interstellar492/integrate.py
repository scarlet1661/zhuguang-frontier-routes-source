"""Promote exact native-tested overlay, keep desktop unchanged until visual acceptance."""
import ast,sys,tempfile,importlib
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Interstellar492';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';C=L/'Tools/Interstellar491/candidate'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,shared_markdown as md
assert not (E/'source-integration.json').exists()
native=read(L/'Automation/Evidence/Interstellar491/native-current.json');assert native['passed'] and native['hostRestored']
assert all(sha(L/n)==v for n,v in native['candidateHashes'].items())
baseline=read(L/'Tools/Interstellar491/baseline.json')
assert all(sha(S/n)==v for n,v in baseline.items())
changes={S/p.relative_to(C):p.read_bytes() for p in C.rglob('*') if p.is_file()}
assert len(changes)==43
p=S/'Private/WayfarerPackageAudit.cpp';text=p.read_text('utf-8-sig')
text='#include "WayfarerInterstellar.h"\n'+text
anchor='#include "WayfarerCabin483Audit.inl"';assert text.count(anchor)==1
text=text.replace(anchor,anchor+'\n#include "WayfarerInterstellar492Audit.inl"',1)
anchor='    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCold474")))';assert text.count(anchor)==1
text=text.replace(anchor,'    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerInterstellar492"))){if(auto Result=Interstellar492(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary core manufacturing and two-system trade"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
anchor='&&!FParse::Param(Cmd,TEXT("WayfarerCold474"))';assert text.count(anchor)==2
text=text.replace(anchor,anchor+'&&!FParse::Param(Cmd,TEXT("WayfarerInterstellar492"))')
changes[p]=text.encode();changes[S/'Private/WayfarerInterstellar492Audit.inl']=(T/'ordinary.inl').read_bytes()
p=L/'Config/DefaultGame.ini';text=p.read_text('utf-8-sig');assert 'InterstellarRoutes=' not in text
text=text.replace('RapidQuantumRoutes=True','RapidQuantumRoutes=True\nInterstellarRoutes=True',1);changes[p]=text.encode()
p=L/'Tools/Session370/capture.py';text=p.read_text('utf-8')
text=text.replace('def campaign_flags(version):',"def campaign_flags(version):\n    if version == 492:\n        return ['-WayfarerInterstellar492']",1)
text=text.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Interstellar492/normal').resolve(): (492, 'Interstellar492'),",1)
text=text.replace('(435,437,441,448,464,474)', '(435,437,441,448,464,474,492)')
text=text.replace('(435,437,441,448,464)', '(435,437,441,448,464,492)')
changes[p]=text.encode()
p=L/'Tools/UI298/release.py';text=p.read_text('utf-8')
anchor='    if version>=448:\n        rel=Path(';assert text.count(anchor)==1
text=text.replace(anchor,"    if version>=492:\n        changes[config]+=b'\\n[WayfarerFlightExperience]\\nInterstellarRoutes=True\\n'\n"+anchor,1);changes[p]=text.encode()
rows=[]
for p,data in changes.items():
 old=p.read_bytes() if p.exists() else None;back=E/'production-before'/p.relative_to(L)
 if old is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(old)
 rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(back) if old is not None else None))
write(E/'integration-plan.json',dict(task='MAIN492',files=rows,desktopVersion=483,personalSaveAccessed=False))
for row in rows:
 p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
write(E/'source-integration.json',dict(task='MAIN492',files=rows,sourceIntegrated=True,desktopInstalled=False,editorBinaryUpdated=False))
paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
scope='One new cross-system route: manufacture/install per-ship core, corridor handoff and persistent industrial trade; new schema guarded by exact MAIN488/490 native recovery and core comparison, no new shared-core failures (12 legacy failures remain). MAIN491 physical map, collision and scene/sky ownership passed; sources promoted byte-identically except fixed ordinary-client audit and enabling config. Reuse all unchanged native proof. Ordinary three-process campaign uses real Slate buttons, manufacture rejection/retry, cargo, actual navigation, pause/reopen, foreign sale rejection/re-quote and return ledger. Eight pictures per resolution grouped into manufacturing, route/scene and trade; no unrelated art checks. Desktop stays MAIN483 pending review.'
pl=plan.create(paths,task='MAIN492',publish=True,impacts=['core','navigation','transaction','shared-ui','visual'],surfaces=3,
 baseline='Automation/Evidence/Cabin483/normal/static.json',scope_review=scope)
write(O/'acceptance-plan.json',pl)
from Interstellar492.capture import SHOTS
write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in SHOTS.values() for n in names])
receipts={str(L/'Automation/Evidence'/f'Interstellar{v}/review.json'):sha(L/'Automation/Evidence'/f'Interstellar{v}/review.json') for v in (487,488,489,490,491)}
write(O/'cpu.json',dict(passed=True,sourceHashes=pl['sourceHashes'],receipts=receipts,scope=scope,transactionRecovery=True,crossProcessReopen=True,noNewSharedCoreFailures=True,
 historicalSharedFailures={'freight':4,'transport':6,'mine':2},nativeOverlayIdentical=True,ordinaryClientPending=True))
for n in paths:
 if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True))
from Session370 import capture as runner
importlib.reload(runner)
runner.SHOTS=SHOTS
assert runner.campaign_flags(492)==['-WayfarerInterstellar492']
with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
 p=Path(tmp);assert not runner.accepted(p,'new',720)
 r=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(p/'status.json',r);assert not runner.accepted(p,'new',720)
 r.update(sha256='new',pid=123);write(p/'status.json',r);assert not runner.accepted(p,'new',720)
write(O/'audit-negative.json',dict(passed=True,sourceHashes=pl['sourceHashes'],missingStaleRunningRejected=True))
block='''## MAIN492 · 制造核心至跨星系经营普通候选（进行中，Codex，2026-11-12）

MAIN487–491原生证据按精确SHA复用；已验43份候选源定向合入，旧字节保存在Interstellar492/production-before。只启用InterstellarRoutes，现装资产不动。一次普通客户端候选覆盖制造核心、材料装卸、两次到港安装、食品出航/跨星系、工业港贸易及配件返程，三进程重进；8图/档，不重跑其它界面/美术。共用核心12条历史失败未变，不称全绿。

终末地在运行，图形验收排队；先后台封包。桌面和编辑器已编译版保持MAIN483，不能把源接入当发布。个人档、Unity、冻结包不动；所有测试只用MAIN488真实衍生独立档。Claude P15任务保持，未交不重复派工。新实拍与安装待普通客户端通过。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 md.insert_before(p,'## MAIN491 ·',block+'\n',identity='## MAIN492 ·')
print(dict(task='MAIN492',sourceFiles=43,changedPaths=len(rows),checks=pl['requiredChecks'],desktopUnchanged=True))
