"""Record only the verified MAIN242 source boundary; never modifies frozen art."""
from pathlib import Path
import hashlib, json, sys

L=Path(__file__).resolve().parents[1]
O=L/'Automation/Evidence/EncounterRuntime242-20261030'
ROOT=L.parent
def read(p): return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

runs=sorted(O.glob('runtime-*/status.json'))
assert runs
R=runs[-1].parent
status=read(R/'status.json')
assert status['state']=='completed' and status['passed'] and status['productionUnchanged'] and status['pid'] is None
assert status['gpu'] is False and status['desktopChanged'] is False
audit=read(R/'encounter242-verification.json')
assert audit['passed'] and all(x['passed'] for x in audit['checks'])
after=read(R/'production-after.json')
assert all((L/k).is_file() and sha(L/k)==v for k,v in after.items()), 'Source/production changed since audit'
protected=read(O/'protected-before.json')
allowed={'Starship-Unreal-Lab\\Plugins\\WayfarerRuntime\\Source\\WayfarerRuntime\\Private\\WayfarerClientAuditCommandlet.cpp'}
changed=[k for k,v in protected.items() if not (ROOT/k).is_file() or sha(ROOT/k)!=v]
assert set(changed)==allowed, changed
assert len(sys.argv)==2
cleanup_path=Path(sys.argv[1]).resolve()
assert cleanup_path.is_relative_to((L/'Automation/Evidence').resolve())
cleanup=read(cleanup_path)
assert cleanup['state']=='completed'
assert all(not Path(x['path']).exists() for x in cleanup['deleted'])
source=[p for p in (L/'Plugins/WayfarerRuntime/Source').rglob('*') if p.is_file() and ('EncounterUI' in p.name or p.name=='WayfarerClientAuditCommandlet.cpp')]
regressions={}
for name in ('client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226'):
    report=read(R/(name+'-verification.json'))
    assert report['passed'],name
    regressions[name]={'passed':True,'evidence':(R/(name+'-verification.json')).relative_to(L).as_posix()}
receipt={
    'id':'ART-UI-04-runtime-MAIN242','date':'2026-10-30','status':'partial-read-only-boundary-compiled-and-cpu-verified',
    'contract':'Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json',
    'contractSha256':sha(L/'Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json'),
    'sourceUpdated':True,'compiled':True,'installed':False,'gpuVerified':False,'authoritativeEncounterBackend':False,'combatEnabled':False,
    'desktopChanged':False,'personalSaveAccessed':False,'unityChanged':False,'authorPackagesChanged':False,
    'implemented':[
        'WFEncounterUI::Read(FSource,FContext): nullable snapshot/component/target/response/escape/result boundary; never invent normal/clear/zero.',
        'WFEncounterUI::Context(Game): reads existing pause/modal/terminal/read-only/flight/exit/crew-save-failure flags and their retry owner without advancing or writing.',
        'Live Read(Game) intentionally returns unavailable until an authoritative encounter backend exists. No fake enemies, command registration or UI changes.',
        'Transient epoch/uint64-sequence cursor accepts committed payloads, ignores malformed/duplicate/stale events, baselines explicitly on real load/view changes, consumes held events without replay, bounds delivery to latest 64.',
        'Battle cooling has no implicit cold-chain repair mapping. Null repair fields remain hidden. Ending never grants intent or automatically resumes freight.'
    ],
    'notImplemented':[
        'Encounter spawning/AI/combat/health/damage/costs, authoritative commands and atomic encounter persistence.',
        'Actual target projection/clipping, text/layout/widget binding, new HUD or GP008 effects, and runtime refresh scheduling.',
        'Full IF-25 through IF-35 authority. Source input types are adapter preparation, not evidence that the game provides all contract fields.',
        'Shipping/client/GPU interaction or visual acceptance. MAIN240 robot candidate is also still uninstalled.'
    ],
    'cpu':{'checksPassed':len(audit['checks']),'checksTotal':len(audit['checks']),'evidence':R.relative_to(L).as_posix(),'regressions':regressions,'module':read(R/'module-identity.json')},
    'history':[{'evidence':p.parent.relative_to(L).as_posix(),'state':read(p)['state'],'error':read(p).get('error')} for p in runs],
    'fixesDuringReview':['First compilation rejected two null-value test arguments; fixed the explicit Value conversion, production unchanged.',
                         'A lower stale event batch must not rewind the cursor; only explicit load Baseline can lower it. Added stale-batch and repeat-success regressions.'],
    'sourceSha256':{p.relative_to(L).as_posix():sha(p) for p in source},
    'protection':{'entries':len(protected),'expectedChanged':changed,'contentBinariesConfigUnchanged':True,'frozenMain241ContractUnchanged':True},
    'cleanup':{'bytesRemoved':cleanup['bytesRemoved'],'receipt':cleanup_path.relative_to(L).as_posix()},
    'claude':'No new author blocker. Keep MAIN241 pinned; finish E241-01 through E241-03 in the same new P1, then complete the main formal UI deliverable. No frozen repack or invented live bindings.',
}
assert receipt['contractSha256']=='4647d4bc6920d501f6d2d91f5bd56769de165ca2d60ccdff42b701c901fb96b1'
write(O/'review.json',receipt)
write(L/'Docs/ArtContracts/ART-UI-04-runtime-main242-review.json',receipt)

def section(p,title,body):
    original=p.read_text('utf-8-sig')
    assert title not in original, 'Already recorded; do not duplicate'
    head,rest=original.split('\n',1)
    result=head+'\n\n'+body.strip()+'\n\n'+rest.lstrip('\n')
    assert p.read_text('utf-8-sig')==original,'Concurrent document update; reread instead of overwriting'
    p.write_text(result,encoding='utf-8')
n=len(audit['checks']);gib=cleanup['bytesRemoved']/1024**3
section(ROOT/'Starship-Interior/docs/并行开发.md','## MAIN242 ·',f'''## MAIN242 · 遭遇只读接口准备与CPU回归完成（2026-10-30）

继续MAIN241。UI-04-P1目前只有source-p1，尚无staging-p1，不提前安装制作中文件。新增WFEncounterUI只读输入边界、现有暂停/终端/保存失败上下文、瞬态事件游标；缺项保持null，未知威胁不回落普通C建议，战斗冷却不冒充货物冷链故障，事件按真实component/state载荷。读档/换视图显式Baseline，重复/坏载荷/旧批次安全丢弃；暂缓期间消费不播放，恢复不补播。游标只服务呈现，绝不是持久日志；单批最多交付最新64条。

{n}/{n}项原生C++专项通过；NullRHI独立合成档的原货运/航行/装卸/船员维修/失败恢复/读档与原界面回归通过，证据`{R.relative_to(L).as_posix()}`。首轮两处测试空值类型转换编译失败已修，保留失败证据；审阅另修旧批次倒退游标，补重复成功事件反例。未改存档格式或玩法规则。

这是部分只读接入准备：live Read(Game)仍unavailable，没有遭遇权威后端、下令执行、战斗伤害/保存事务、目标投影、HUD/特效绑定；不宣布IF-25～35已全部实现。新C++源留在Unreal工程，正式DLL仍MAIN238、桌面MAIN233-r2，不混装尚未实机通过的MAIN240机器人代码。未做GPU/实际Play，无新游戏画面；所有子进程已结束。个人档不访问、Unity/Claude源及冻结包不变，MAIN241契约原SHA不变。已清本轮结束宿主再生缓存{gib:.3f} GiB，源、Content、模块、日志和证据保留。

回执`Docs/ArtContracts/ART-UI-04-runtime-main242-review.json`。无新增作者阻断；Claude继续MAIN241原契约，将三组小返修一次并入新P1后立即完成整套正式界面，不重复P0、不因本轮新增C++源码改成已安装绑定；美术细节后排。
''')
section(L/'Docs/ArtRequests.md','## MAIN242：', '''## MAIN242：工程只读接口准备通过；Claude继续完成UI-04-P1主交付

[工程回执](ArtContracts/ART-UI-04-runtime-main242-review.json)。MAIN241契约及原SHA不变，没有新增作者阻断。工程新增nullable/暂停失败门禁/事件去重边界，但live遭遇数据仍不可用，不能据此把installedSource改为非null；原三个false保持。此轮不需要另出补包。

**直接给Claude的连续提示词：**

先读MAIN241契约、下方MAIN241完整任务及MAIN242回执。先把E241-01未知值、E241-02保存失败/暂停门禁、E241-03事件载荷与去重一次合入当前source-p1；小修后立刻完成主要项目ART-UI-04-P1整套正式界面，不等待另一次派工。覆盖威胁与识别、导航页脱离/自卫、Tab详情、受损与独立冷链共存、丢失/未确认结果、终端/暂停/只读/保存失败、读档和玩家C接回货运。短句、一处一事，不加无用说明或虚构读数。

按MAIN241确定的IF-25～35与holdReason/retryCommandId出正式绑定，planned与installedSource=null继续分开；本轮C++只是准备，不是战斗后端已经存在。事件反例包含冷却失效不能记成推进恢复、空载荷不崩溃、暂停恢复不补播、旧批次不能令成功通知重复；UI不得自行推进状态或触发开火。沿用现有布局保护区，完成1080p/720p、两行警示和长名；复用GP007/008/009，只新增契约要求的自卫意图图标。

完整交付可编辑布局、稳定ID文案、字段/状态/归属、事件夹具、CPU拼板、只读检查器与反例、README边界、契约SHA和manifest/FILELIST/SHA256SUMS到新staging-p1。原P0、机器人P1及其它冻结包原样保留，不写Unreal/Unity/存档；三标记false，CPU图不标实机。完成后写共享日志。没有明确阻断就不要重复精修旧资源，非阻断美术细节放整套正式资源之后；只清本轮已结束的再生缓存。
''')
section(L/'README.md','## MAIN242：',f'''## MAIN242：遭遇界面只读边界完成，尚未启用战斗

新增源码准备了未知值、暂停/保存失败与事件去重接口，{n}项专项及原货运/维修/读档CPU回归通过。没有遭遇权威后端或新的UI画面；Claude正在制作UI-04-P1，原包和MAIN241契约冻结。正式工程模块仍MAIN238，桌面MAIN233-r2。此轮未用GPU、未接触个人存档或Unity，已清结束缓存{gib:.3f} GiB。

[验证回执](Docs/ArtContracts/ART-UI-04-runtime-main242-review.json) · [Claude连续提示词](Docs/ArtRequests.md)。下方为历史记录。
''')
print(json.dumps({'recorded':'MAIN242','checks':n,'cleanupGiB':round(gib,3),'installed':False,'gpu':False},ensure_ascii=False))
