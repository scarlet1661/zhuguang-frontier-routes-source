"""Record the scoped UI/service increment and reuse unchanged accepted transactions."""
import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel463'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,crlf
from Workflow.plan import create
def ref(p):return dict(path=str(p),sha256=sha(p))
ui=E/'native/20261111-173512-743873';service=E/'native/20261111-174813-704764';robot=E/'native/20261111-175141-364512'
for p in (ui/'native.json',ui/'reopen.json',robot/'native.json'):assert read(p)['passed'],str(p)
assert [x['name'] for x in read(service/'native.json')['checks'] if not x['passed']]==['service executor reaches C03 diagnostic station without authorization']
final=read(robot/'input-hashes.json')['candidate']
for n,h in final.items():assert sha(T/n)==h,n
assert read(robot/'production-source-hashes.json')==sources()
assert read(service/'input-hashes.json')['candidate']==final
old=read(ui/'input-hashes.json')['candidate'];delta=sorted(n for n in set(old)|set(final) if old.get(n)!=final.get(n))
allowed={'candidate/'+n for n in ('Public/WayfarerGameplay.h','Private/WayfarerGameplay.cpp','Private/WayfarerCabinPresentation.cpp','Private/WayfarerInteraction.cpp','Private/WayfarerVesselBinding.h','Private/WayfarerVesselBinding.cpp','Private/WayfarerEngineerPawn.cpp','Private/WayfarerInterface226.cpp','Private/WayfarerInterface231.cpp')}
assert set(delta)<=allowed,delta
unchanged=[]
for p in (L/'Tools/Vessel459/candidate').rglob('*'):
 if not p.is_file() or not any(k in p.name for k in ('Economy','Business','Catalog','Manufacturing','Session','Shipbuilding','ShipProfile','Fleet','Vessel.cpp','Vessel.h','SaveStore')):continue
 q=T/'candidate'/p.relative_to(L/'Tools/Vessel459/candidate');assert q.is_file() and sha(q)==sha(p),str(q)
 unchanged.append(ref(q))
safety=[]
for folder in (E/'native').iterdir():
 assert read(folder/'host-restored.json')['passed']
 for p in folder.glob('*-safety.json'):
  s=read(p);assert s['windows']==s['endpoints']==0;safety.append(ref(p))
for p in T.glob('*.py'):ast.parse(p.read_text('utf8'))
scope='Existing MAIN450/459 transactions and MAIN462 physical switching. Actual F2 Slate callbacks verify quote/collect/switch/cancel/read-only, rejected disk writes and retry once, independent process restore. Added C03-mounted diagnostic/pump/store surfaces and transient physical station anchors; actual E/range checks, actual robot arrival and K01 restoration. Owned pump stock display uses inventory even before next departure. No new repair/economy rules or save fields. Ordinary client, pixels, complete C03 repair/kit use and publication are pending.'
plan=create([p.relative_to(L).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN463',test_only=True,impacts=['ui','transaction','navigation'],scope_review=scope)
write(E/'test-plan.json',plan)
review=dict(task='MAIN463',nativeIncrementPassed=True,ordinaryClientPassed=False,gpuVerified=False,installed=False,playable=False,desktop=448,editor=448,
 ui=ref(ui/'native.json'),reopen=ref(ui/'reopen.json'),services=ref(service/'native.json'),robot=ref(robot/'native.json'),
 sourceHashes=final,unchangedTransactions=unchanged,uiReuseDelta=delta,uiReuseReason='Later delta only physical station access, device stock display and robot goal resolution; shipyard UI/controller and transaction files unchanged.',
 servicesReuseReason='Final product source hashes exactly match the service run. Only the harness changed: correct world frame/physics ticking and disable unrelated player movement; focused robot arrival passed.',
 priorCore=ref(L/'Automation/Evidence/Vessel459/review.json'),fullCoreRerun=False,knownPriorCoreFailures=12,
 results=dict(uiChecks=24,robotFrames=390,robotSeconds=19.5,robotFeetCm=[-330,226.8,68.58],pumpStock=0,physicalServices=['engineering','pump','equipment']),
 correctedFailures=['Compile: JSON key type and literal-format constraints; corrected implementation.','NullRHI UI host lacked Slate initialization; reused existing NullApplication/NullRenderer without OS windows.','Service test called crew:hire instead of internal hire; fixed harness command only.','New owned inventory showed legacy free pump; corrected device presentation to read owned count.','First robot test did not advance the game world; with real world ticks the same product source reached the C03 station.'],
 remaining=['C03 physical repair-kit access and a full repair-use path before public Playable enable.','C03-specific local deck map; existing K01 schematic must not mislabel C03 rooms.','Stage assets/bindings into an ordinary client and review boarding, cockpit/device fonts, glass, lighting and cargo at720p/1080p.','Publish only the accepted ordinary client and then update desktop/editor.'],
 claudeContract=ref(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-top-main462.json'),claudeTaskUnchanged=True,authorReworkRequired=False,
 safety=safety,hostRestored=True,noBackgroundTests=True,personalSaveAccessed=False,authorFlagsUnchanged=True,
 gpuObservation=dict(playerActivity=[],externalBusyPercent=3.614,continuousIdleGatePassed=False,newImages=False),
 cleanup=ref(E/'cleanup.json'),cleanupBytes=read(E/'cleanup.json')['bytes'],images=read(E/'figures/index.json'))
write(E/'review.json',review);write(L/'Docs/ArtContracts/ART-SHIP-C03-shipyard-main463-review.json',review)
write(E/'workflow-tests.json',dict(passed=True,scope='Exact source identities, preserved transactions, composed receipts, Python syntax and cleanup references; not a visual or full regression claim',planSHA256=sha(E/'test-plan.json')))
current=read(E/'native-current.json');current.update(hostRestored=True,noBackgroundTests=True,combined=ref(E/'review.json'));write(E/'native-current.json',current)
block='''## MAIN463 · 雪鸮船坞入口与舱内服务（Codex，2026-11-11，隔离原生通过）

Tools/Vessel463在MAIN462实际船型组合上接F2船坞“维修／建造／船队”，直接使用已验造船和换船事务，不另算材料、费用或工期。真实Slate按钮回调通过接收飞船、查看船队、确认换船、取消与只读原因；实际独立档锁文件拒写时保留报价、原船及钱货，重试只提交一次，长按Enter和旧确认不重复。正常Runtime换上C03实体，另一进程恢复同一船型与存档。补料/开工复用已验原生规则，只测新增面板拒写重试、搬运车守卫和四段工期显示，不重跑整趟经济循环。

接入三处C03实体服务：作者两制冷柜54×27cm屏分别用诊断台／泵组界面，现有封闭备件柜前面挂60×30cm设备屏，不假造开口或新道具。E实际射线、可达距离、远处禁用、旧红隼幽灵入口不出现通过。工位与在船范围为临时船型数据，随地点高度基准更新；切回红隼恢复原工位，切回雪鸮只注册三处。新发现拥有泵芯库存的空柜在靠港时被旧提示写成“1件、免费领用”，已让设备呈现读取实际库存0件；不改领用/维修/费用规则。

机器人通过原雇佣入口生成，现有作业执行器改读当前船型诊断工位。最终390帧×0.05s到达(-330,226.8,68.58)cm，目标地面68.5cm、原贴地偏移0.08cm，无瞬移，无授权不推进维修。首轮宿主未推进世界帧，机器人停在途中；补正常世界Tick后同一产品源码到岗通过，只重跑该分支。三处服务与切船证据按最终源码完全相同复用。早期编译类型/格式、NullRHI缺Slate初始化、内部雇佣命令名问题均已修，失败记录保留。

本轮仍为完整地图原生无图形验收；尚未完成雪鸮抢修包实体领用、完整维修链、船型舱内地图和普通客户端画面。C03 Playable=false；桌面/编辑器仍MAIN448，没有安装审计DLL或改个人档。一次只读采样无玩家、GPU约3.6%，未做连续20秒图形门禁或新实拍；本轮两张附图为原生数据说明图。回执Vessel463/review.json及shipyard-main463-review，不以CPU通过代替发布。

Claude仍按MAIN462做登船梯活动踏步r1：顶平台仅向气闸内允许3cm，外轮廓/枢轴/下段行程不动，≤2200新增面/0贴图/2CPU图/2次尝试；备用同包踏面碰撞与通行表。目录未见r1冻结件，不把旧停止报告当新成品；无新返修和重复派工，风挡/屏/货梯不重包。N374-01留实际UI11。所有测试结束、宿主恢复、零窗口/端点/键鼠；个人档未访问、Unity与作者冻结包不动。按计划清918,212,547字节同SHA重复构建备份，唯一回退与全部独有证据保留。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 replace_section(p,'## MAIN463 · 雪鸮船坞入口与舱内服务','## MAIN462 · 雪鸮完整地图船型装配',block)
 assert p.read_bytes()==crlf(p.read_bytes())
print('MAIN463 recorded: native UI and physical services accepted; ordinary client not released.')
