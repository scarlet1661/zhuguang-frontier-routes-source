"""Finalize only a successful fixed MAIN243 CPU candidate, never install it."""
from pathlib import Path
import hashlib,json,sys
L=Path(__file__).resolve().parents[1];ROOT=L.parent;O=L/'Automation/Evidence/RobotDuty243-20261030'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
runs=sorted(O.glob('runtime-*/status.json'));R=runs[-1].parent;status=read(runs[-1])
assert status['state']=='completed' and status['passed'] and status['productionUnchanged'] and status['pid'] is None
audit=read(R/'engineer-runtime-verification.json');duty=audit['robot239']['duty243']
assert audit['passed'] and duty['passed'] and all(c['passed'] for c in duty['checks'])
after=read(R/'production-after.json')
assert all((L/k).is_file() and sha(L/k)==v for k,v in after.items()),'Candidate source changed since run'
protected=read(O/'before.json')
names={'Private/WayfarerEngineerPawn.cpp','Private/WayfarerEngineerRuntimeAudit.cpp','Private/WayfarerRobotPresentation.cpp','Public/WayfarerEngineerPawn.h','Public/WayfarerRobotVisual.h'}
allowed={'Starship-Unreal-Lab\\Plugins\\WayfarerRuntime\\Source\\WayfarerRuntime\\'+n.replace('/','\\') for n in names}
changed=[k for k,v in protected.items() if not (ROOT/k).is_file() or sha(ROOT/k)!=v]
assert set(changed)==allowed,changed
assert len(sys.argv)==2
cleanupPath=Path(sys.argv[1]).resolve();assert cleanupPath.is_relative_to((L/'Automation/Evidence').resolve())
cleanup=read(cleanupPath);assert cleanup['state']=='completed'
assert all(not Path(x['path']).exists() for x in cleanup['deleted'])
regressions={}
for n in ('client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer','repair230','interface225','interface226','interface231','flight233','flight-space235','flight-visual237','encounter242'):
    p=R/(n+'-verification.json');assert read(p)['passed'],n;regressions[n]=p.relative_to(L).as_posix()
source=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
allNames=names|{'Private/WayfarerRobotClearance.cpp','Private/WayfarerRobotDutyAudit.cpp'}
receipt={
 'id':'ART-GP-006-ROBOT-duty-MAIN243','date':'2026-10-30','status':'candidate-full-duty-cpu-passed-not-installed',
 'authorPackageSha256':'af53778d9ef2c1513f12cc7c2ac61725153875eeac0cfe36e63c313486f488f1',
 'compiled':True,'cpuVerified':True,'gpuVerified':False,'installed':False,'desktopChanged':False,
 'normalHumanInitializationChanged':False,'gameplayRulesChanged':False,'collisionGeometryChanged':False,'saveFormatChanged':False,
 'personalSaveAccessed':False,'unityChanged':False,'frozenAuthorPackageChanged':False,
 'implemented':['Explicit EnableRobotCandidate hook uses accepted 21-bone P1 only in the fixed isolated audit; normal spawn stays human.',
  'Full conservative fold envelope checks current collision and visible static triangles including NoCollision covers; flat safe berth selection uses both. Missing CPU buffers fail closed.',
  'Fold/unfold freezes on pause, terminal/read-only/save failure; movement/attendance require ready state. Wheels follow actual displacement.',
  'Robot path planner lazily validates whole grid edges against actual visual tyre support; rejects unsupported diagonal shortcuts without weakening gap/slope limits or changing floors.',
  'Double presentation tick limit accepts the exact float .1f supplied by the actor, retaining the maximum allowed tick rather than rejecting every legitimate tick.'],
 'cpu':{'checksPassed':len(duty['checks']),'frames':duty['frames'],'movingFrames':duty['movingFrames'],'travelCm':duty['travelCm'],
        'realFlow':['hire','stow','real medical contract/load/departure/fault','NoCollision obstruction refuses unfolding','partial unfold/freeze/resume','player yield',
                    'actual material-authorization wait at station','write rejection/freeze/retry','synthetic disk reopen','diagnose/isolate/fetch/replace/retest','return and stow without duplicate cost'],
        'evidence':R.relative_to(L).as_posix(),'regressions':regressions,'module':read(R/'module-identity.json')},
 'history':[{'evidence':p.parent.relative_to(L).as_posix(),'state':read(p)['state'],'error':read(p).get('error')} for p in runs],
 'failedFindingsAndFixes':['Old flat berth still hit a visual cover in the full fold envelope: include full shape clearance in berth search.',
  'Float .1f promoted to double exceeded .1, freezing all candidate ticks: use the representable caller limit.',
  'Capsule-clear diagonal crossed a raised visual cover and exceeded 2.1cm support gap: validate complete path edges; no geometry/tolerance change.',
  'Test initially treated durable permission state as physical arrival: wait for both phase and actual Attendance.AtStation. Retain failed evidence.',
  'The rejected-write frame still truthfully records physical AtStation after freezing. Replaced an incorrect no-physical-presence assertion with all-frame durable-state equality while frozen; did not change gameplay to satisfy the test.'],
 'pending':['Same-source Shipping cook must preserve required CPU ground/clearance buffers.',
  'GPU full cycle/materials/automatic LOD, wheel-floor contact, doorway turns, stow/unstow and real camera gameplay with synthetic saves.',
  'Performance of real-time visual queries/path search and conservative envelope false refusals under normal gameplay.',
  'Only after same-source real-client verification may normal character binding/install or desktop publishing change. Old MAIN239 images cannot certify MAIN243.'],
 'authorFeedback':'No author repair requested. Freeze P1; these failures are engine adaptation/test issues. Do not change rig, weights, mesh or package flags.',
 'sourceSha256':{n:sha(source/n) for n in sorted(allNames)},
 'protection':{'entries':len(protected),'expectedChanged':changed,'contentBinariesConfigAndFrozenPackageUnchanged':True},
 'cleanup':{'bytesRemoved':cleanup['bytesRemoved'],'receipt':cleanupPath.relative_to(L).as_posix()}}
write(O/'review.json',receipt);write(L/'Docs/ArtContracts/ART-GP-006-ROBOT-duty-main243-review.json',receipt)
gib=cleanup['bytesRemoved']/1024**3
p=ROOT/'Starship-Interior/docs/并行开发.md';old=p.read_text('utf-8-sig')
start=old.index('## MAIN243 ·');end=old.index('\n## MAIN242 ·',start)
body=f'''## MAIN243 · 机器人完整协作候选CPU通过，未安装（2026-10-30）

延续用户授权，Discovery PID41956约87% GPU，本轮始终NullRHI、普通令牌、合成UUID档，无GPU/窗口/输入/UAC。开工时UI-04-P1尚未冻结；期间收到完整包，已由MAIN244单独验收。Claude机器人48文件原SHA af53778d…88f1不变，无作者返修。

显式候选绑定P1后，{len(duty['checks'])}项完整协作检查通过：待命收起、真实合同/冷链故障、可视无碰撞障碍禁止展开、部分展开暂停/终端/只读冻结、玩家让行、真实到岗待授权、磁盘拒写冻结/显式重试、合成重开、诊断隔离领件更换复测、返回收起和不重复扣费。{duty['frames']}帧，其中{duty['movingFrames']}移动帧，真实路线{duty['travelCm']/100:.2f}m。原货运/航行/装卸/人类船员/读档/界面及MAIN242回归通过。

保留全部失败：旧平整待命点仍碰可视盖板，选址补全收展包络；.1f转double超过.1导致逐帧冻结，修比较边界；只验胶囊的斜路径跨压板支撑间隙超限，补完整边段支撑检查，不抬整车、不放宽间隙或改地板；测试误将permission状态当已到岗，改为同时要求真实Attendance；拒写当帧仍在工位是事实，最后将错误的“冻结不得物理到岗”断言改为“冻结各帧持久状态完全不变”，不为测例改玩法。源码已编译在固定隔离宿主，不覆盖正式DLL。

证据`{R.relative_to(L).as_posix()}`，回执`Docs/ArtContracts/ART-GP-006-ROBOT-duty-main243-review.json`。{len(protected)}项保护快照仅五个预期源码变化，Content/地图/正式模块/配置/作者包不变。正常Initialize仍人类；正式模块MAIN238、桌面MAIN233-r2。剩余同源Shipping CPU缓冲、GPU材质/动态LOD/轮地接触/全周期和运行查询性能；不以CPU通过冒充实机。清理结束宿主再生缓存{gib:.3f}GiB，源/Content/Binaries/合成档/证据保留，全部测试已结束。
'''
assert p.read_text('utf-8-sig')==old
p.write_text(old[:start]+body+old[end:],encoding='utf-8')
p=L/'README.md';old=p.read_text('utf-8-sig');head,rest=old.split('\n',1)
body=f'''## MAIN243补充：机器人完整协作候选CPU通过

{len(duty['checks'])}项真实舱内协作检查通过：收展、让行、维修、保存失败和合成重开，已修待命净空、逐帧冻结与斜路径支撑。原玩法/存档格式及正式人类初始化不变。尚未做同源Shipping/GPU，故未安装机器人或更新桌面；GPU繁忙时继续排队。已清结束缓存{gib:.3f}GiB。

[工程回执](Docs/ArtContracts/ART-GP-006-ROBOT-duty-main243-review.json) · [本轮UI验收及Claude提示词](Docs/ArtRequests.md)。以下为历史记录。
'''
assert '## MAIN243补充：' not in old and p.read_text('utf-8-sig')==old
p.write_text(head+'\n\n'+body+'\n'+rest.lstrip('\n'),encoding='utf-8')
print(json.dumps({'recorded':'MAIN243','checks':len(duty['checks']),'frames':duty['frames'],'cleanupGiB':round(gib,3),'installed':False},ensure_ascii=False))
