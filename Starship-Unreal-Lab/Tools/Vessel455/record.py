"""Record only new outcomes, author scope and retained limitations."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel455'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before,replace_section
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms-r1'
def ref(p):return dict(path=str(p),sha256=sha(p))
current=read(E/'native-current.json');repair=read(E/'repair-current.json')
assert current['passed'] and repair['passed'] and current['productionSourceHashes']==repair['productionSourceHashes']==sources()
N=Path(current['folder']);R=Path(repair['folder']);n=read(N/'native.json');r=read(R/'native.json')
assert n['passed'] and r['passed'] and not n['contacts'] and not r['contacts']
for folder in [*list((E/'mechanisms').iterdir()),*list((E/'repair-sweep').iterdir())]:
 assert read(folder/'host-restored.json')['passed']
 for phase in ('compile','mechanisms'):
  x=read(folder/(phase+'-safety.json'));assert x['windows']==x['endpoints']==0 and x['exitCode'] in (0,7)
for phase in ('create','reload'):
 x=read(E/'repair-native'/(phase+'-safety.json'));assert x['windows']==x['endpoints']==0 and x['exitCode']==0
for name,row in [('native-current.json',current),('repair-current.json',repair)]:
 row.update(hostRestored=True,noBackgroundTests=True);write(E/name,row)
assert read(E/'repair-native/geometry-review.json')['passed'] and read(E/'clip-fix-check.json')['passed']
prompt='''先读 MAIN455 回执和 ART-SHIP-C03-lift-support-main455.json。candidate-p1-mechanisms-r1（319d288f…）的三件原生导入与401位置收放复测通过，E454-01/02关闭，无新增返修，不重渲、不重包。相邻6_0/6_1与点名四块同处两扇门、同一0.5cm内让位和≥2.5cm厚度范围，接受。主架舱门0.30cm为作者真实三角采样净隙，按灰模保留，不要求载荷模拟。

工程勘误：MAIN454诊断裁交缺少轴向包围约束，X≈−1425并非原生腿部顶点范围；原生最靠后−1394.202cm，与作者一致。工具已修、旧证据保留，已获准裁口不影响舱内通行，不为此重包。

主要任务：C03货梯支承与导向候选。复用现有滑架、平台、三坡边及cargo_lift时序；两侧边梁内做可收纳的两级剪叉或等效支承，只补支承、滑块、连接件。不改平台220×200cm、260cm外移、230cm升降、门洞、坡边、装卸路线或船体轮廓，不增加操作、碰撞规则或真实载荷模拟。
范围（船体UE厘米）：左侧X−886…−866、右侧X−654…−634；随滑架Y−440…−240区间移动。货梯0…0.5随原滑架外移，Y整体减260；0.5…1展开连接固定在上位的滑架和下降平台。收纳Z−30…−22，展开留在滑架与平台之间，最低不低于平台下表面；不进入平台中央和搬运通道，不高出原平台。若包络容不下，在两次有效尝试内报告精确缺口，不扩大轮廓或改既有机构。
读取Vessel455/routes.json和native-current对应native.json为路线参考；四货位与端点来自冻结markers。实际搬运车用SourceData/runtime-cargo-bindings.json，不能只拿180×200×200检查箱替代。工程会用实际车和托盘复验新支承。俯仰随坡、轮速扣除平台载运、托盘水平已接，32U实际模型全流程通过，作者不重做路径。
另建source-p2-lift-support / candidate-p2-lift-support；≤12新增分件、总计≤1800三角、仅LOD0，槽只用已安装mat_0003（裸金属）/mat_0000（深色），不新贴图。交厘米FBX（既有轴系）、可编辑源、父子关系、可计算的位姿关系/关键帧、局部扫掠、reuse清单；最多两张低成本检视图，无长片/整船重渲。不能用可见间隙伪装断开的支承；说明哪个滑块固定、哪个沿槽滑动，承力/液压数值不要求。
验收：现有机构端点不变，支承不断开、无自身非铰接交叉，不碰门/坡边/平台/实际载货路径，收纳不高出原平台且不扩闭合外包络。正式动力学与碰撞由工程决定，作者验证标记保持false。

备用：同包补各支承件的材质/绑定表和装卸时序可见状态，不新增页面、操作、键位、规则或收费。主项两次无解则只交具体失败范围与备用，不为保持忙碌做其它精修。
保留概念源、所有冻结包、Unity、存档和正式工程。只用CPU、遵守资源限额和失败停止，清理重复临时物。共享日志使用shared_markdown，N374-01仍留下一次实际UI11交付。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
contract=LAB/'Docs/ArtContracts/ART-SHIP-C03-lift-support-main455.json'
write(contract,dict(task='MAIN455',goal='Complete visible mechanical support of the existing playable-greybox cargo lift, without changing cargo geometry or timing.',
 source='source-p2-lift-support',delivery='candidate-p2-lift-support',basePackage=ref(P/'SHA256SUMS.txt'),
 mechanisms=ref(P.parent/'candidate-p1-mechanisms/data/mechanisms-p1.json'),originalMechanisms=ref(P.parent/'staging-p0/data/mechanisms.json'),
 routes=ref(E/'routes.json'),nativeCargo=ref(N/'native.json'),roverBindings=ref(LAB/'SourceData/runtime-cargo-bindings.json'),
 frame='ship-local UE cm, +X forward, +Y starboard, +Z up; original pivots and FBX axis convention unchanged',
 bands=dict(leftX=[-886,-866],rightX=[-654,-634],stowedY=[-440,-240],stowedZ=[-30,-22],carriageShiftY=-260,platformLowerZ=-230),
 budget=dict(newPartsMax=12,trianglesTotalMax=1800,lod='LOD0 only',slots=['mat_0003','mat_0000'],newTextures=0,cpuDiagnosticImagesMax=2,attempts=2),
 preserve=['deck','hull outline','platform dimensions','hatches','three ramps','cargo paths','all old joints and timings','collision/gameplay/save rules'],
 minimumDelivery=['FBX new pieces only','editable sources','parent/local transforms and evaluable motion','bounded contact/sweep evidence','reuse list','material/binding/state table'],
 acceptance=['connected support at all lift phases','no non-joint self intersections or interference with door/ramps/platform/cargo','no added height above stowed platform','no larger closed silhouette'],
 backup='Same-package material bindings and pose visibility table; no new UI or mechanics',
 stop='Within two attempts, report exact unmet envelope instead of enlarging existing geometry or making unrelated polish',
 authorFlags=dict(installed=False,unrealVerified=False,gpuVerified=False),prompt=ref(E/'claude-prompt.txt')))
cleanup=read(E/'cleanup.json')
review=dict(task='MAIN455',status='C03 full 32U cargo loop accepted in isolated native geometry; E454-01/02 repaired and closed. Not a playable/released C03.',
 cargo=dict(native=ref(N/'native.json'),routes=ref(E/'routes.json'),frames=n['frames'],units=32,bays=4,maxWheelGapCm=n['maxWheelGapCm'],maxTiltDegrees=n['maxTiltDegrees'],
     scope='Actual installed rover contact meshes and pallet bodies, pitch/roll floor following, lift/platform/flap sequencing, block/resume and final parking. Cargo remains level; wheel visual travel excludes platform transport.',
     oracle='BodyInstance geometry query with explicit response parameters and a known floor-penetration positive control. Sampled every 0.1 second; not a continuous swept-volume proof.'),
 repaired=dict(package=ref(P/'SHA256SUMS.txt'),native=ref(R/'native.json'),imported=ref(E/'repair-native/geometry-review.json'),changedFbx=3,wholeShipTriangles=11558,
     closed=['E454-01','E454-02'],samples=401,contacts=0,authorMinClearanceMainDoorCm=.30,
     scopeDecision='Accept adjacent 6_0/6_1 inside the same two door files with unchanged outer surface and 0.5cm/2.5cm limits; no new outline or joint change.',
     limitation='Author shortest triangle clearance quoted as authored; native verified blocking contacts, not an independent shortest-surface-distance computation.'),
 erratum=ref(E/'diagnostic-correction.json'),clipRegression=ref(E/'clip-fix-check.json'),
 reused=['Cargo451 economic/queue compatibility and transactions','Vessel453 unchanged walkable deck/routes','Vessel454 unchanged joint matrices, ramps and source assets'],
 invalidEvidence=[dict(folder='20261111-134603-725882',reason='Synthetic state omitted industry, so parts were not an enabled good. Fixed fixture; not a cargo pass.'),
     dict(folder='20261111-134935-169003',reason='Queue and support ran, but component response filtered WorldStatic in the engineering overlap query. Geometry acceptance uses later corrected query only.')],
 remaining=['Ship-specific robot navigation/work sites','Actual port berth and full-ship clearances','Safe vessel selection and full user save restore','Ordinary Shipping visual and interactive C03 acceptance'],
 authorNext=ref(contract),prompt=ref(E/'claude-prompt.txt'),images=read(E/'figures/index.json'),
 installed=False,gpuVerified=False,playableShip=False,desktop=448,editor=448,personalSaveAccessed=False,unityChanged=False,
 frozenPackagesChanged=False,productionSourceUnchanged=True,hostRestored=True,noBackgroundTests=True,cleanupBytes=cleanup['bytes'])
write(E/'review.json',review)
receipt=LAB/'Docs/ArtContracts/ART-SHIP-C03-cargo-mechanisms-main455-review.json';write(receipt,review)
registry=LAB/'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--candidate-p1-mechanisms-r1.json';row=read(registry)
row.update(engineeringReceipt=str(receipt),engineeringReceiptSha=sha(receipt),engineeringStatus='native mechanical repairs accepted; no runtime install',allowedNext=str(contract));write(registry,row)
block=f'''## MAIN455 · 雪鸮实物装卸与坡边联动（Codex，2026-11-11，隔离原生通过）

复用Cargo451队列与Vessel454实际船体，新增Tools/Vessel455隔离适配：四轮随坡俯仰/横滚、托盘水平、轮角扣除货梯载运，货门/外移/下降/地面坡边/回升/甲板坡边的联动顺序。四个8U货位在实际资产场景连续32U装入、卸出、受阻冻结/移开恢复、最后归位；14694帧，采样车/货物对船体及地面阻挡交叠0，轮底差最大0.031419cm、倾角5.079608°。货物归库后仍等待车归位，全部机构收纳后才结束。仅独立场景，不冒称已在完整游戏选到雪鸮。

本轮收到作者candidate-p1-mechanisms-r1（319d288f…20文件）。只导入/重开三件；槽、两UV、法线/绕序通过，位置最大0.000128949cm、法线0.351843°。局部修订后401收放位置原生交叠0，E454-01/02关闭；相邻6_0/6_1在原两扇门内同0.5cm让位/2.5cm厚度限制，接受。主架0.30cm余量为作者三角采样值，未冒称UE独立最短距离或真实载荷通过。

工程勘误：上轮裁交脚本漏轴向包围约束，使内衬交点伸出实际腿部；X≈−1425不是原生顶点。原生−1394.202与作者一致。已修工具并用旧失败点验证，保留旧证据，不要求作者重包。装卸测试首轮合成档漏industry导致配件未入队，第二轮几何查询被游戏通道过滤；两次不当作净空通过，最终显式查询含穿地阳性样本通过。旧UI/经济/走路未重复验。

作者下一任务已先在聊天告知，契约ART-SHIP-C03-lift-support-main455.json：只补现有货梯两侧有限包络内的支承/滑块/连接件，≤12件/1800面/两个现装槽，无新纹理，不改行程和既有路径；备用同包绑定/可见状态表，两次尝试上限。内衬/门不重做，N374-01留实际UI11。

证据Vessel455/review.json，2张CPU原生数据图（非实拍）；全部宿主恢复、进程退出、零窗口/端点、无GPU/OS输入。保留个人档（未访问）、Unity、概念源/作者冻结包；清理{int(cleanup['bytes'])}字节同SHA重复构建备份，唯一回退/源/日志/资产保留。桌面/编辑器仍448；下一工程为机器人船型路径、港口净空和安全换船，再做普通客户端实拍发布。

'''
for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
 text=p.read_text(encoding='utf-8-sig');a=text.index('## MAIN455 · 雪鸮实物装卸与坡边联动');b=text.index('## MAIN454 · 雪鸮起落架与货梯机构增量',a)
 assert text[a:b].count('\n## ')==0,'A concurrent section appeared; merge explicitly'
 replace_section(p,'## MAIN455 · 雪鸮实物装卸与坡边联动','## MAIN454 · 雪鸮起落架与货梯机构增量',block)
insert_before(LAB/'Docs/总体策划.md','**MAIN454当前状态','''**MAIN455当前状态（2026-11-11）**：C03四货位32U装卸、搬运车随坡、货梯坡边顺序在隔离实际网格中通过；新三件返修关闭内衬/前架门干涉。作者继续货梯支承小样；工程仍需机器人船型路径、泊位与安全换船、完整Shipping/GPU。桌面/编辑器448，不把灰模验收写成新船已发布。

''',identity='**MAIN455当前状态')
insert_before(LAB/'Docs/美术资源与优化清单.md','MAIN449当前作者任务：','''MAIN455当前作者任务：机构返修r1已原生通过、无重包；按ART-SHIP-C03-lift-support-main455.json补货梯两侧支承/导向，原行程/平台/路线不变。备用同包绑定与状态表，≤12件/1800面/2现装槽/0贴图，最多2图/2尝试。此前MAIN449等“当前”均属历史，不重开。

''',identity='MAIN455当前作者任务：')
print(dict(receipt=str(receipt),cargo='passed',mechanicalRepairs='closed',desktop=448,cleanupBytes=cleanup['bytes']))
