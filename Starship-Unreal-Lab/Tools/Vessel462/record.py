import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel462'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,crlf
from Workflow.plan import create
def ref(p):return dict(path=str(p),sha256=sha(p))
main=E/'native/20261111-165713-368084';local=E/'native/20261111-170036-898524';robot=E/'native/20261111-170714-585367';final=E/'native/20261111-171304-328596'
for p in (main/'native.json',main/'reopen.json',robot/'native.json',final/'native.json',final/'reopen.json'):assert read(p)['passed'],str(p)
lr=read(local/'native.json');assert [x['name'] for x in lr['checks'] if not x['passed']]==['C03 robot spawns at accepted home with actual berth offset']
current=read(final/'input-hashes.json')['candidate']
for n,h in current.items():assert sha(T/n)==h,n
assert read(final/'production-source-hashes.json')==sources()
allowed={'candidate/'+n for n in ('Private/WayfarerEngineerPawn.cpp','Private/WayfarerGameRuntime.cpp','Private/WayfarerRobotGround.cpp','Private/WayfarerVesselBinding.cpp','Private/WayfarerVesselBinding.h','Public/WayfarerEngineerPawn.h','Public/WayfarerRobotGround.h')}
reuse=[]
for folder in (main,local,robot):
 before=read(folder/'input-hashes.json')['candidate'];delta={n for n in set(before)|set(current) if before.get(n)!=current.get(n)};assert delta<=allowed,delta
 reuse.append(dict(receipt=ref(folder/'native.json'),changedPaths=sorted(delta),reason='Later changes add berth-height rebasing and its robot surface cache, correct cabin bounds and C03-only spawn, and cargo world/local Feet conversion. Fleet transaction and cargo algorithms unchanged. Each affected branch has later targeted evidence.'))
core=[]
for p in (L/'Tools/Vessel459/candidate').rglob('*'):
 if not p.is_file() or not any(k in p.name for k in ('Economy','Business','Catalog','Manufacturing','Session','Shipbuilding','ShipProfile','Fleet','Vessel.cpp','Vessel.h','SaveStore')):continue
 q=T/'candidate'/p.relative_to(L/'Tools/Vessel459/candidate')
 assert q.is_file() and sha(p)==sha(q),str(q)
 core.append(dict(path=q.relative_to(T).as_posix(),sha256=sha(q)))
safety=[]
for folder in (E/'native').iterdir():
 assert read(folder/'host-restored.json')['passed']
 for p in folder.glob('*-safety.json'):
  s=read(p);assert s['windows']==s['endpoints']==0;safety.append(ref(p))
for p in T.glob('*.py'):ast.parse(p.read_text('utf8'))
paths=[p.relative_to(L).as_posix() for p in T.rglob('*') if p.is_file()]
plan=create(paths,task='MAIN462',test_only=True,impacts=['core','navigation','transaction'],scope_review='Actual normal-map startup and owned vessel switching, cargo and robot integration, navigation to a surface port and reference-height rebasing. Reuse unchanged MAIN459 state/migration/economy checks with its 12 known baseline failures. This is the NullRHI engineering phase only; ordinary client, same-build visuals and publication remain unverified.')
write(E/'test-plan.json',plan)
review=dict(task='MAIN462',nativeIntegrationPassed=True,ordinaryClientPassed=False,installed=False,gpuVerified=False,playable=False,desktop=448,editor=448,
 status='Normal-map C03 composition accepted in isolated NullRHI; not a released playable ship.',
 main=ref(main/'native.json'),reopen=ref(main/'reopen.json'),cargoCoordinates=ref(local/'native.json'),robot=ref(robot/'native.json'),flight=ref(final/'native.json'),flightReopen=ref(final/'reopen.json'),
 reuse=reuse,unchangedCoreFiles=core,priorCore=ref(L/'Automation/Evidence/Vessel459/review.json'),fullCoreRerun=False,knownPriorCoreFailures=12,
 changes=['Prepare C03 scene/cargo/instruments before atomic switch; failed writer keeps current ship.','Normal Initialize reconstitutes chosen vessel; hidden K01 visual/collision actors are restored on switching back.','Cargo player avoidance uses ship-local feet for the cargo tick only; game world feet preserved.','Port height change rebases vessel/player/robot/cache together, preserving route, pose and wheel history.'],
 results=dict(switchCredits=1027,loadedWaterUnits=1,afterWaterCredits=988,hangarRootZ=98.5,surfaceRootZ=96.49998807907105,surfaceFloorZ=-165.50001192092896,clearanceCm=2,robotHomePadLocalTopZ=-28,robotFeetAtHangarZ=70.58,flightCrewCredits=947),
 correctedFailures=['First compile: incomplete unique pointer in generated UObject teardown and harness value/vector types; fixed and compiled.','Robot diagnostic expected deck -30cm rather than authored pad -28cm; strict corrected target70.58 passed, no geometry change.','Flight harness Previous variable shadowing; fixed test only.','Surface arrival used hangar reference, leaving4cm instead of2cm; synchronized rebase fixed and independent reopen matched.'],
 authorReceipt=ref(E/'p6-receipt.json'),claudeContract=ref(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-top-main462.json'),authorBlockingRepairs=[],
 remaining=['Physical C03 repair/kit service and normal fleet selection bindings before public Playable enable.','Bake the accepted runtime/asset bindings into an isolated ordinary client, then same-build boarding/cargo/flight and720p/1080p glass/fonts/lighting review.','Publish and update desktop only after ordinary-client acceptance; do not install this commandlet DLL.'],
 safety=safety,hostRestored=True,personalSaveAccessed=False,noBackgroundTests=True,authorFlagsUnchanged=True,cleanup=ref(E/'cleanup.json'),cleanupBytes=read(E/'cleanup.json')['bytes'],images=read(E/'figures/index.json'))
write(E/'review.json',review);write(L/'Docs/ArtContracts/ART-SHIP-C03-runtime-main462-review.json',review)
write(E/'workflow-tests.json',dict(passed=True,scope='Python syntax, exact final source identities, receipt composition and preserved core file identity; no client/GPU claim',planSHA256=sha(E/'test-plan.json')))
c=read(E/'native-current.json');c.update(hostRestored=True,noBackgroundTests=True,combined=ref(E/'review.json'));write(E/'native-current.json',c)
block='''## MAIN462 · 雪鸮完整地图船型装配（Codex，2026-11-11，隔离原生通过）

Tools/Vessel462候选已接真实WayfarerPlay的Runtime::Initialize及停靠换船：提交前准备船体、四货位模型、货梯、三仪表和座位；写盘失败保留当前船及原档，重试成功才切换。红隼原Actor/碰撞与货位能恢复，不复制钱包或物资。完整地图实测雪鸮→红隼→雪鸮余额均1027CR；真实买1U净水后988CR，搬运车完成货梯装入/归位，独立进程重开货物与船型一致。复用MAIN459已验事务/迁移/核心，不重复旧UI与逐面检查；其12项历史核心失败仍保留，未称完整核心全绿。

修复真实组合问题：玩家世界坐标只在cargo Tick内换算为船内坐标，地面上人在高处搬运车下方不再误挡；实际路线中仍阻挡，移开恢复，世界Feet随后恢复。机器人通过正常雇佣入口出生于原停放台，21骨原件复用。早期验收误把停放台当甲板，漏掉2cm台面：实际轮底70.58cm正确；更正为严格基准后通过，非模型返修。

再走启明→青禾地表：关梯/起飞、量子、暂停恢复、自动落坪、重新开梯及退出重进通过。发现原机库基准使地表离地4cm，改为地点切换时船体/玩家/同一机器人/缓存地面统一平移，落坪余量2cm；不重置机器人、不将参考系位移算轮速。初始根Z98.5→96.499988，船员预留80CR后余额947；与净水装货验收是不同独立档，不混账。保存格式/经济核心和货运算法未再改，只有受影响分支复测。

收到P6停止报告7334d5d5…12文件：上段为曲面门板，原平面斜梯假设撤回；作者两次尝试按约停止，无FBX。已先在聊天给完整MAIN462提示词：选择A，顶平台收起仅允许向气闸内多3cm，外蒙皮/轮廓/两个枢轴/下段行程不动；做活动踏板与必要支承，踢面≤20cm、有效踏面≥25cm，旧梯先展、踏板后展，支持停止反向；≤2200新增面、0贴图、最多2CPU图/2尝试。备用同包真实踏面碰撞盒与通行表。另目录candidate-p6-boarding-treads-r1，旧坡道暂用，不阻塞本轮；N374-01留实际UI11。

本轮是完整地图无图形组合验收，不是普通客户端实玩或发布。C03 Playable=false，正式源码/桌面/编辑器仍MAIN448；尚需船型物理维修/备件及正常选船入口、普通客户端资源绑定和同版720p/1080p画面。GPU只有一次低负载采样，未执行20秒门禁或新实拍，不以忙碌作为未拍原因。两张附图为原生数据CPU说明图。回执Vessel462/review.json及runtime-main462-review；宿主全恢复、无后台测试，零窗口/端点/键鼠，个人档未访问，Unity/冻结包不动。按已核对清单清1,049,385,768字节同SHA重复构建备份，保留有效回退和全部失败证据。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 replace_section(p,'## MAIN462 · 雪鸮完整地图船型装配','## MAIN461 · 雪鸮登船与驾驶座交互',block)
 assert p.read_bytes()==crlf(p.read_bytes())
print('MAIN462 native composition recorded; ordinary-client phase pending; desktop448 preserved')
