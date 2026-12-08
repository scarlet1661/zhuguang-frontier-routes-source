"""Promote the accepted source overlay; leave desktop and editor binaries untouched."""
import ast,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cold474';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,shared_markdown as md
from Cold474.capture import SHOTS,seed
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not (E/'source-integration.json').exists() and not (O/'acceptance-lock.json').exists()
r=read(L/'Automation/Evidence/Cold473/review.json')
assert r['status']=='native-pass-shipping-pending' and r['coreNewFailures']==0
for name in ('native','reopen','storage','restoration'):
    row=r['evidence'][name];p=Path(row['path']);assert sha(p)==row['sha256'] and read(p)['passed'],name
overlay=read(L/'Tools/Cold473/overlay.json');changes={}
for row in overlay['files']:
    p=L/'Tools/Cold473/candidate'/row['path'];q=S/row['path']
    assert sha(p)==row['candidateSHA256'] and sha(q)==row['productionSHA256'],row['path']
    changes[q]=p.read_bytes()
p=S/'Private/WayfarerPackageAudit.cpp';raw=p.read_text('utf-8-sig')
assert 'Cold474(' not in raw
raw=raw.replace('#include "WayfarerVessel464Audit.inl"','#include "WayfarerVessel464Audit.inl"\n#include "WayfarerCold474Audit.inl"',1)
old='&&!FParse::Param(Cmd,TEXT("WayfarerVessel464"))';assert raw.count(old)==2
raw=raw.replace(old,old+'&&!FParse::Param(Cmd,TEXT("WayfarerCold474"))')
anchor='    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerVessel464")))'
assert raw.count(anchor)==1
raw=raw.replace(anchor,'    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCold474"))){if(auto Result=Cold474(R,*Person)){PresentationMetrics=Result;Check(TEXT("C03 standby cold freight and actual derated navigation"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
changes[p]=raw.encode()
q=S/'Private/WayfarerCold474Audit.inl';assert not q.exists();changes[q]=(T/'shipping.inl').read_bytes()
p=L/'Tools/Session370/capture.py';raw=p.read_text('utf-8-sig')
assert 'WayfarerCold474' not in raw
raw=raw.replace('def campaign_flags(version):','def campaign_flags(version):\n    if version == 474:\n        return [\'-WayfarerCold474\']',1)
anchor='        normal_roots = {';assert raw.count(anchor)==1
raw=raw.replace(anchor,anchor+'\n            (LAB/\'Automation/Evidence/Cold474/normal\').resolve(): (474, \'Cold474\'),',1)
anchor='normal_version in (435,437,441,448,464)';assert raw.count(anchor)==1
raw=raw.replace(anchor,'normal_version in (435,437,441,448,464,474)',1)
changes[p]=raw.encode()
note='''## MAIN474 · 雪鸮备用冷却普通客户端发布准备（Codex，2026-11-11）

仅接入 MAIN473 已验的20文件候选，补同一普通客户端的三阶段定向验收入口；保存逐文件回退，桌面/编辑器二进制继续 MAIN464 r3。沿用原生整趟12U冷链、X/C/暂停、拒写重试、schema22/envelope31迁移和185历史状态结果，12条既有核心失败保留，不重跑旧材质/机构/UI。P9备用收口不导入，P7/P8仍待原样实拍，不混入本次发布。

Shipping只用同一独立已装12U冷链档：启明离港→主冷却故障、备用接管→常规进近按75%位移与速度→X刹停/C恢复→保存、另一进程续航→远望交付拒写/原位重试→真实货梯卸货→第二次重进。计划每档3张（限速进近、恢复导航、到港账本），不重做资源导入或已验经济对照。三段使用真实运行时场景净空与控制入口，内部加速模拟和固定观察点不称人工驾驶。

开工门禁有用户游戏 client-win64-shipping.exe，GPU约90.5%，只做CPU封包；图形须无游戏并连续20秒≤15%。同版实拍与跨进程验收通过后才更新桌面。个人档完全不访问，Unity、冻结包与共享材质不动，后台普通权限、零窗口/OS输入。作者继续MAIN473双喷口GP008映射及同包绑定回退，无新派工或重包。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN473 · P9备用收口',note,identity='## MAIN474 · 雪鸮备用冷却普通客户端发布准备')
rows=[]
for q,data in changes.items():
    old=q.read_bytes() if q.exists() else None;b=E/'production-before'/q.relative_to(L)
    if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
    rows.append(dict(path=q.relative_to(L).as_posix(),beforeSHA256=sha(q) if old is not None else None,
                     rollback=str(b) if old is not None else None))
write(E/'source-integration-plan.json',dict(task='MAIN474',files=rows))
for row in rows:
    q=L/row['path'];assert (sha(q) if q.exists() else None)==row['beforeSHA256']
    q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(changes[q]);row['afterSHA256']=sha(q)
write(E/'source-integration.json',dict(task='MAIN474',sourceIntegrated=True,files=rows,
    desktopInstalled=False,editorBinaryUpdated=False,personalSaveAccessed=False))
baseline='Automation/Evidence/Vessel464/normal-r3/static.json'
current=plan.source_hashes();old=read(L/baseline)['sourceHashes']
paths=[str(plan.SOURCE/k) for k in current if old.get(k)!=current[k]]
paths += [p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file() and p.suffix in ('.py','.inl')]
paths += ['Tools/UI298/release.py','Tools/Session370/capture.py']
scope='Exact 20 accepted MAIN473 product files, no asset/config changes; ordinary C03 standby cooling + persistent fault + conventional navigation derating. Native complete voyage, atomic refusal/retry, exact reopen and 185 historic states reused. Twelve historical core failures unchanged, not reported as passing. Added audit plumbing only. One loaded independent cold campaign, real world clearance, X/C/pause, two process reopens, delivery refusal/retry and C03 unloading. Exactly three representative screenshots per resolution. GPU and desktop release remain gated; no P7/P8/P9 installation.'
pl=plan.create(paths,task='MAIN474',publish=True,impacts=['core','transaction','navigation','visual'],surfaces=1,baseline=baseline,scope_review=scope)
write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in SHOTS.values() for n in names])
refs={k:r['evidence'][k] for k in ('navigation','voyage','native','reopen','core','storage','restoration')}
write(O/'cpu.json',dict(passed=True,sourceHashes=current,reusedEvidence=refs,productSourceOverlay=r['evidence']['overlay'],
    knownPriorCoreFailures=12,newCoreFailures=0,noProductChangesSinceAcceptedOverlay=True,
    auditOnlyChanges=['WayfarerPackageAudit.cpp','WayfarerCold474Audit.inl'],scope=scope))
from Session370 import capture as runner
runner.SHOTS=SHOTS
# Module was imported before its fixed allowlist changed. Inspect the exact newly written file.
text=(L/'Tools/Session370/capture.py').read_text('utf-8-sig')
assert "return ['-WayfarerCold474']" in text and "(474, 'Cold474')" in text
with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as tmp:
    target=Path(tmp);assert not runner.accepted(target,'new',720)
    stub=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
    write(target/'status.json',stub);assert not runner.accepted(target,'new',720)
    stub.update(sha256='new',pid=123);write(target/'status.json',stub);assert not runner.accepted(target,'new',720)
write(O/'audit-negative.json',dict(passed=True,sourceHashes=current,missingStaleRunningRejected=True))
for p in paths:
    if p.endswith('.py'):ast.parse((L/p).read_text('utf-8-sig'))
write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,captureCount=6,seedSHA256=sha(seed())))
print(dict(sourceDelta=len(pl['sourceDelta']),captures=6,checks=pl['requiredChecks']))
