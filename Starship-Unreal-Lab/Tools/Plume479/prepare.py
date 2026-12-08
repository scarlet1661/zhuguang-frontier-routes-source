"""Install the already accepted P10 rendering source and freeze its narrow release plan."""
import ast,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Plume479';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,shared_markdown as md
from Plume479.capture import SHOTS,seed
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not (E/'source-integration.json').exists()
review=L/'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main478-review.json';r=read(review)
assert read(Path(r['visualReview']['path']))['passed'] and sha(Path(r['visualReview']['path']))==r['visualReview']['sha256']
overlay=read(L/'Tools/Plume475/overlay.json');changes={}
for row in overlay['files']:
    p=L/'Tools/Plume475/candidate'/row['path'];q=S/row['path']
    assert sha(p)==row['candidateSHA256'] and sha(q)==row['productionSHA256'];changes[q]=p.read_bytes()
p=S/'Private/WayfarerPackageAudit.cpp';raw=p.read_text('utf-8-sig')
assert 'Plume479(' not in raw
raw=raw.replace('#include "WayfarerCold474Audit.inl"','#include "WayfarerCold474Audit.inl"\n#include "WayfarerPlume479Audit.inl"',1)
anchor='    if(Phase==108||Phase==109){';assert raw.count(anchor)==1
raw=raw.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPlume479"))){if(auto Result=Plume479(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 plume navigation and pause"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
changes[p]=raw.encode();changes[S/'Private/WayfarerPlume479Audit.inl']=(T/'shipping.inl').read_bytes()
p=L/'Tools/Session370/capture.py';raw=p.read_text('utf-8-sig');assert 'WayfarerPlume479' not in raw
raw=raw.replace('def campaign_flags(version):',"def campaign_flags(version):\n    if version == 479:\n        return ['-WayfarerPlume479']",1)
raw=raw.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Plume479/normal').resolve(): (479, 'Plume479'),",1)
anchor='assert SHOTS.keys()==({125,126,127}';assert raw.count(anchor)==1
raw=raw.replace(anchor,'assert SHOTS.keys()==({108} if normal_version==479 else {125,126,127}',1);changes[p]=raw.encode()
p=L/'Tools/Workflow/plan.py';raw=p.read_text('utf-8-sig')
anchor="    if any(k in base for k in ('flightvisual','material','lighting','presentation')): return 'visual'";assert raw.count(anchor)==1
raw=raw.replace(anchor,"    # MAIN479: this exact renderer owns only GP008 components/material parameters.\n    if base == 'wayfarerdriveplumes330.inl': return 'visual'\n"+anchor,1);changes[p]=raw.encode()
rows=[]
for q,data in changes.items():
    old=q.read_bytes() if q.exists() else None;b=E/'production-before'/q.relative_to(L)
    if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
    rows.append(dict(path=q.relative_to(L).as_posix(),beforeSHA256=sha(q) if old is not None else None,rollback=str(b) if old is not None else None))
write(E/'source-integration-plan.json',dict(task='MAIN479',files=rows))
for row in rows:
    q=L/row['path'];assert (sha(q) if q.exists() else None)==row['beforeSHA256']
    q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(changes[q]);row['afterSHA256']=sha(q)
write(E/'source-integration.json',dict(task='MAIN479',sourceIntegrated=True,files=rows,desktopInstalled=False,editorBinaryUpdated=False,personalSaveAccessed=False))
# Reload the exact, narrowly corrected renderer classification before freezing the plan.
import importlib
importlib.reload(plan)
baseline='Automation/Evidence/Cold474/normal/static.json';current=plan.source_hashes();old=read(L/baseline)['sourceHashes']
paths=[str(plan.SOURCE/k) for k in current if old.get(k)!=current[k]]
paths += [p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file() and p.suffix in ('.py','.inl')]
paths += ['Tools/UI298/release.py','Tools/Session370/capture.py','Tools/Workflow/plan.py']
scope='Three native/isolated-GPU accepted rendering files only. No asset, collision, gameplay, persistence or configuration changes. Reuse MAIN475 component/output/root/switch checks and MAIN478 isolated views. One normal independent C03 departure to conventional navigation, live output and pause/resume; two images per resolution. Do not rerun MAIN474 transactions or voyage. P7/P8/P9 not installed.'
pl=plan.create(paths,task='MAIN479',publish=True,impacts=['visual'],baseline=baseline,scope_review=scope)
assert not pl['fullRegression'] and pl['impacts']==['audit','visual','workflow']
write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in SHOTS[108]])
prior=L/'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main475-review.json';native=read(prior)
for item in native['native']:assert sha(Path(item['path']))==item['sha256']
first,last=[read(Path(item['path'])) for item in native['native']]
assert [x['name'] for x in first['checks'] if not x['passed']]==['actual fleet switch to K01 succeeds']
assert last['passed'] and native['tests']['nativeComponentsVerified'] and native['uniquePassedChecks']==24
assert read(Path(native['native'][1]['path']).parent/'reused-checks.json')['sha256']==native['native'][0]['sha256']
write(O/'cpu.json',dict(passed=True,sourceHashes=current,acceptedOverlay=overlay,reusedNativeReview=dict(path=str(prior),sha256=sha(prior)),
    isolatedVisualReview=dict(path=str(review),sha256=sha(review)),scope=scope))
from Session370 import capture as runner
runner.SHOTS=SHOTS
with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as tmp:
    target=Path(tmp);assert not runner.accepted(target,'new',720)
    stub=dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
    write(target/'status.json',stub);assert not runner.accepted(target,'new',720)
    stub.update(sha256='new',pid=123);write(target/'status.json',stub);assert not runner.accepted(target,'new',720)
write(O/'audit-negative.json',dict(passed=True,sourceHashes=current,missingStaleRunningRejected=True))
for p in paths:
    if p.endswith('.py'):ast.parse((L/p).read_text('utf-8-sig'))
assert plan.classify('Private/WayfarerDrivePlumes330.inl')=='visual' and plan.classify('Private/Unknown.inl')=='core'
write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,exactRendererClassification=True,captureCount=4,seedSHA256=sha(seed())))
note='''## MAIN479 · 雪鸮双尾焰普通客户端接入（Codex，2026-11-12）

MAIN475三处渲染源按原SHA接入，复用24项原生与MAIN478隔离两档贴合实拍；不改资产、灯光、共享核心材质、出力规则、碰撞或存档。P7/P8仍待验、P9不安装。源回退在Plume479/production-before，桌面和编辑器当前MAIN474。

只补普通客户端独立档C启航→真实常规航行出力→Esc暂停/恢复，两档各2图；不用固定假出力，不重跑已通过的冷链货运。沿用无用户游戏、连续20秒GPU≤15%、普通权限/零窗口输入门禁，全部通过才更新桌面及同源编辑器。作者P10无返修，无新增制作缺口，不重渲、不重包。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN478 · 恢复MAIN474',note,identity='## MAIN479 · 雪鸮双尾焰普通客户端接入')
print(dict(sourceDelta=len(pl['sourceDelta']),captures=4,checks=pl['requiredChecks']))
