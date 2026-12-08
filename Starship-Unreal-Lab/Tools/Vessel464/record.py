"""One receipt for the incremental C03 kit/deck path; preserve prior acceptance."""
import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel464'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before,crlf
from Workflow.plan import create
def ref(p):return dict(path=str(p),sha256=sha(p))
n=read(E/'native-current.json');folder=Path(n['folder']);assert n['passed']
for name in ('native.json','reopen.json','host-restored.json'):assert read(folder/name)['passed']
assert sources()==read(folder/'production-source-hashes.json')
for name,h in n['inputs']['candidate'].items():assert sha(T/name)==h,name
prior=read(L/'Automation/Evidence/Vessel463/review.json')['sourceHashes'];now=n['inputs']['candidate']
delta=sorted(k for k in set(prior)|set(now) if prior.get(k)!=now.get(k))
allowed={'candidate/'+x for x in ['Private/WayfarerGameplay.cpp','Private/WayfarerView.cpp','Private/WayfarerInterface226.cpp','Private/WayfarerVesselBinding.h','Private/WayfarerVesselBinding.cpp','Private/WayfarerClientHUD.cpp','Private/WayfarerDeck464.inl']}
assert set(delta)<=allowed,delta
assets={}
for name in ('Vessel452/native','Vessel454/native','Vessel455/repair-native','Vessel456/support-native','Vessel457/carriage-native','Vessel460/cockpit-native','Vessel460/windshield-native','Vessel461/liner-native'):
 for row in read(L/('Automation/Evidence/'+name+'/assets.json'))['meshes'].values():
  p=Path(row['path']);assert sha(p)==row['sha256'];rel=p.relative_to(L/'Automation/Work/Release382Assets').as_posix()
  assets['/Game/'+rel.removeprefix('Content/').removesuffix('.uasset')]=dict(source=str(p),target=rel,sha256=row['sha256'])
b=read(E/'bindings.json');needed=[]
for mesh in b['scene']['meshes']:needed.append(dict(id=mesh['id'],**assets[mesh['path']]))
assert len(needed)==39
write(E/'ordinary-assets.json',dict(task='MAIN464',installed=False,normalClientBuilt=False,meshes=needed,
 bindings=dict(source=str(E/'bindings.json'),target='Content/Vessels/C03/bindings.json',sha256=sha(E/'bindings.json')),
 cookDirectories=sorted({x['target'].rsplit('/',1)[0].replace('Content/','/Game/',1) for x in needed}),
 stageAsUFS='Vessels/C03',materialPolicy='Reuse imported asset dependencies; no new material or texture.',
 receipt=ref(folder/'native.json')))
scope='Mounted C03 cabinet numeric actions call existing MoveRepairKit; actual refused write/retry, return, readonly, physical diagnostic repair, one kit consumption and independent reopen. Four cargo bays and mounted station map coordinates. Ordinary Content binding loads without audit injection. Source/core/transactions from MAIN463 otherwise unchanged. No GPU or normal Shipping claim.'
plan=create([p.relative_to(L).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN464',test_only=True,impacts=['ui','transaction'],scope_review=scope)
write(E/'test-plan.json',plan)
safety=[]
for f in (E/'native').iterdir():
 assert read(f/'host-restored.json')['passed']
 for p in f.glob('*-safety.json'):
  v=read(p);assert v['windows']==v['endpoints']==0;safety.append(ref(p))
for p in T.glob('*.py'):ast.parse(p.read_text('utf8'))
r=dict(task='MAIN464',nativeIncrementPassed=True,ordinaryClientPassed=False,gpuVerified=False,installed=False,playable=False,desktop=448,editor=448,
 native=ref(folder/'native.json'),reopen=ref(folder/'reopen.json'),sourceHashes=now,delta=delta,
 reused=ref(L/'Automation/Evidence/Vessel463/review.json'),unchangedTransactions=True,fullCoreRerun=False,knownPriorCoreFailures=12,
 results=dict(kitPurchaseCR=137,creditsBefore=1027,creditsAfter=890,repairPayment=0,kitConsumed=1,rightBefore=2/3,rightAfter=5/6,bays=4,mapMarkers=5),
 correctedHarnessIssues=['First accepted seed had no parts stock after shipbuilding; port correctly refused. Reused stocked MAIN459 independent seed instead.','Used exact accepted MAIN463 terminal approach points after initial stand was too close to the cabinet. Product source unchanged for both corrections.'],
 normalAssets=ref(E/'ordinary-assets.json'),remaining=['Ordinary Shipping build and same-client720p/1080p boarding, cockpit/window, device/map and cargo review.','Then desktop/editor publication; C03 remains a candidate until that succeeds.'],
 authorTaskUnchanged=ref(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-top-main462.json'),authorReworkRequired=False,
 noNewKitMesh=True,noKitTakingAnimation=True,physicalEntry='Existing closed C03 parts shelf terminal, E then numeric action.',
 safety=safety,hostRestored=True,noBackgroundTests=True,personalSaveAccessed=False,authorFlagsUnchanged=True,
 gpuObservation=dict(playerActivity=[],externalBusyPercent=5.426,continuousIdleGatePassed=False,newImages=False),
 cleanup=ref(E/'cleanup.json'),cleanupBytes=read(E/'cleanup.json')['bytes'],images=read(E/'figures/index.json'))
write(E/'review.json',r);write(L/'Docs/ArtContracts/ART-SHIP-C03-services-main464-review.json',r)
write(E/'workflow-tests.json',dict(passed=True,inputHashes=plan['inputs'],scope=scope,normalAssetCount=len(needed)))
n.update(hostRestored=True,noBackgroundTests=True,combined=ref(E/'review.json'));write(E/'native-current.json',n)
block='''## MAIN464 · 雪鸮备件领用与舱内导览（Codex，2026-11-11，隔离原生通过）

在MAIN463候选上补现有封闭备件柜的屏幕操作：E打开、原数字键领用/归还抢修包，显示本船柜内和随身库存。直接调用已验MoveRepairKit，不新增扣费、库存规则或存档字段；没有把抢修包藏进实心柜体，也没有新增开柜/取物动画。拒写原位重试、陈旧领用不重复、归还、只读守卫及真实E视线通过。原始测试档造船后港口配件为0，正确拒绝购买；改用已验MAIN459有库存独立档。过近站位改为MAIN463已验的终端接近点，未为夹具改交互距离。

同一独立雪鸮档购1件137CR（1027→890），柜面领件后到真实诊断工位，数字操作隔离右推进、接应急旁路，完工消耗1件且不再扣款；右侧由2/3恢复5/6（显示83%），临修损伤仍留港修。拒写不改内存/文件；跨进程重进精确恢复。伤情为独立合成输入，不声称新验证了实际战斗命中。旧造船/换船/货运/机器人回执复用，共享核心12条已知历史失败不重跑、不改为全绿。

M地图改用C03四个实际货位、驾驶位、登船口和三处已装工位，世界位置转本船坐标，随地点高度改变仍对齐，不显示红隼生活区。新增普通Content/Vessels/C03/bindings.json加载入口；最后一次原生运行不再由审计赋值船型绑定，实际读取同一内容文件成功。39个已验原生网格的定向装配清单为Vessel464/ordinary-assets.json，不重新导入作者FBX。

普通Shipping尚未封包/审图，C03 Playable=false，桌面/编辑器仍MAIN448。一次只读观察无玩家、GPU5.4%，未执行持续20秒图形门禁，不能据此声称GPU忙或画面通过。附图为本轮原生数据CPU说明，不是实拍。下一步按清单装入普通客户端，定向验登船、驾驶玻璃/字体、设备与地图、货运，成功才发布；不重复已通过的经济/机构检查。

Claude仍执行MAIN462活动踏步r1与同包碰撞/通行备用项，目录尚无r1冻结包；无需返修本轮柜体、风挡、仪表或重复出包，N374-01留实际UI11。回执Vessel464/review.json与services-main464-review。所有进程结束且宿主恢复，清理同SHA重复构建回退，唯一恢复件、源码、独立档、失败证据均保留；个人档未访问、Unity/冻结包不动。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 insert_before(p,'## MAIN463 · 雪鸮船坞入口与舱内服务',block,identity='## MAIN464 · 雪鸮备件领用与舱内导览')
 assert p.read_bytes()==crlf(p.read_bytes())
print('MAIN464 recorded; normal publication remains pending.')
