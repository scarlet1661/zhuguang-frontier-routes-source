"""Record partial acceptance and precise author repairs, without editing the packages."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel454'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,insert_before
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms'
def ref(p):return dict(path=str(p),sha256=sha(p))
native=read(E/'native-current.json');rover=read(E/'rover-current.json');N=Path(native['folder']);R=Path(rover['folder'])
rn=read(N/'native.json');rr=read(R/'native.json');cleanup=read(E/'cleanup.json')
assert not rn['passed'] and rr['passed']
assert [c['name'] for c in rn['checks'] if not c['passed']]==['gear sweep does not overlap hull deck or doors']
assert native['productionSourceHashes']==rover['productionSourceHashes']==sources()
for run in [*list((E/'mechanisms').iterdir()),*list((E/'rover').iterdir())]:
    assert read(run/'host-restored.json')['passed']
    for phase in ('compile','mechanisms'):
        s=read(run/(phase+'-safety.json'));assert s['windows']==s['endpoints']==0 and s['exitCode'] in (0,7)
for key,row in (('native-current.json',native),('rover-current.json',rover)):
    row.update(hostRestored=True,noBackgroundTests=True);write(E/key,row)
assert sha(P/'SHA256SUMS.txt')=='eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f'
assert read(E/'native/assets.json')['passed'] and read(E/'nose-door-contact.json')['meshIntersections']
repairs=[dict(id='E454-01',file='staging-p0/fbx/SM_C03_Interior.fbx',component='inner_liner',
    problem='The retained inner liner crosses all three legs. Native simple-shape contacts and source-triangle clipping independently reproduce it; cutting only SM_C03_Hull leaves this second skin in the gear bay.',
    evidence=[ref(N/'native.json'),ref(E/'liner-intersections.json')],
    allowedScope='Only lower inner lining at Z <= -40 cm in the three existing gear-well regions. Nose X300..500 Y-70..70; main X-1426..-1160 Y260..420 and mirror. The extra rear strip is limited to the measured outer-tube contact at X about -1425. Do not cut any walkable floor, stairs, cabin wall or roof. If more scope is needed, report the exact triangles before extending.',
    target='No true triangle intersection or native blocking overlap throughout the documented gear and door motion. At least 0.2 cm clearance to moving parts wherever the liner remains; surrounding support/cabin geometry unchanged.'),
    dict(id='E454-02',files=['fbx/SM_C03_Gear_Nose_DoorA.fbx','fbx/SM_C03_Gear_Nose_DoorB.fbx'],
    pieces=['gear_nose_doorA_4_0','gear_nose_doorA_5_0','gear_nose_doorB_4_1','gear_nose_doorB_5_1'],
    problem='Nose pad intersects open door inner faces from the native sample t=.72. Source triangle clipping confirms t=.72-.75, near X428.5..450.9, abs(Y)50.896..51.001, Z-110.11..-107.27 cm. This is not solely a Chaos contact margin.',
    evidence=[ref(N/'native.json'),ref(E/'nose-door-contact.json')],
    allowedScope='Local inner-face relief <=0.5 cm, retaining at least2.5 cm plate thickness where modified. Preserve closed exterior surface, hinges, paths, pad diameter, feet and all other mechanical pieces. If this cannot reach clearance within two attempts, report instead of shrinking the gear or changing outline.',
    target='No triangle crossing during full motion and minimum 0.2 cm actual clearance to the pad, including facet interiors/edges; vertex/face-centre samples alone are insufficient.')]
prompt='''请按 MAIN454 回执处理 C03 机构的两处最小返修，先读回执与两份几何定位证据；candidate-p1-mechanisms、staging-p0 和概念源冻结不动。

主任务：在 source-p1-mechanisms-r1 / candidate-p1-mechanisms-r1 另目录收口。
E454-01：只处理 SM_C03_Interior 的 inner_liner，三个起落架舱位内、Z≤−40 cm 的下部内衬。新船腹有洞，旧内衬仍完整，原生和源三角都确认穿架。前舱 X300..500/Y±70；主舱 X−1426..−1160/Y260..420 及镜像。−1400后方扩展仅为X≈−1425的实测接触，不准扩到生活/通行空间。甲板、驾驶七阶、舱内墙顶、外轮廓和机构不动。完整收放不相交；保留内衬到运动件净隙≥0.2 cm。
E454-02：仅 SM_C03_Gear_Nose_DoorA/B 的内部局部，重点 doorA_4_0/5_0、doorB_4_1/5_1。t=.72起原生接触，源三角在 .72–.75确认；交叠区域约X428.5..450.9、|Y|50.896..51.001、Z−110.11..−107.27。优先内侧让位≤0.5 cm、改动处板厚≥2.5 cm，闭合外表面/轴心/动作不变；不缩盘、不挪接地点。全程无交叠，净隙≥0.2 cm，补三角/边界检查，不能只取顶点和面心。

三坡边原生试件双向通过，不返修。主架1.3/1.7cm仍为灰模余量；现装甲板厚10cm与作者假设一致，无需新增真实载荷模拟。已验坐舱通路、19件导入、UV与未改机构复用，不重跑整套旧检查。
最小交付：只交以上三件改动FBX、可编辑源/脚本、reuse清单、局部差异与定向证据。最多两张低成本剖面/线框，无长片、不重渲整船、不出重复全包。两次有效尝试仍不满足时写明实际缺口停止。

备用项：只用现有机构数据，补一份 transfer-sequence.json + 简短说明，列驻车、收坡边、开门、滑出、下降、放地面坡边、收坡边、提升、滑入、放甲板坡边的先后约束；标明滑架/平台带哪些件、甲板和地面坡边何时不能开。装货/卸货可逆复用，不决定时长、规则、质量或新模型。供工程把现装搬运车调姿与原货运时序接上。

保留所有冻结包、Unity、存档与正式工程；只用CPU，遵守资源限额、增量构建和失败停止。共享日志用shared_markdown，清理可复用结果以外的重复临时物。作者标记仍false，不把CPU/原生回执称为GPU或可玩整船通过。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
review=dict(task='MAIN454',package=ref(P/'SHA256SUMS.txt'),status='Native import and mechanism transforms accepted; ramp/actual rover contact prototype accepted; full mechanism acceptance blocked by E454-01/02.',
    imported=ref(E/'native/geometry-review.json'),nativeMechanisms=ref(N/'native.json'),rover=ref(R/'native.json'),
    accepted=dict(parts=19,combinedParts=31,combinedTriangles=11472,slots=5,uvLayers=2,
        maxImportedPositionErrorCm=.000152587890625,maxImportedNormalErrorDegrees=.3657205137894957,
        maxHierarchyVertexErrorCm=max(x['maxVertexErrorCm'] for x in rn['poses']),
        mechanicalInterlocks='Open deck flaps prevent lift movement; ground flap only lowers at the ground endpoint. Restore folded flaps before movement.',
        roverRoutes=[{k:v for k,v in x.items() if k!='trace'} for x in rr['routes']],
        deckThicknessCm=10,authorCountsReused=True,oldInteriorWalkingReused='Vessel453/review.json'),
    revisions=repairs,geometryEvidence=dict(liner=ref(E/'liner-intersections.json'),noseDoor=ref(E/'nose-door-contact.json')),
    rejectedHarnessEvidence=['20261111-132138-559940 rover used complex tracing against simple-only convex ramp contacts. Corrected query mode; old apparent wheel lift/ground pass not used.',
       '20261111-131809-716889 gear complex queries omitted simple door contacts. Corrected; final native report includes four nose-door patches.'],
    limits=['101-step native sweep is sampled, not a mathematical continuous proof',
        'Rover test uses actual installed contact meshes and a kinematic four-wheel surface-follow prototype; no vehicle dynamics, loaded full cargo queue or production integration',
        'Production Rover currently translates and steers wheels but has no chassis pitch/roll; implement in C03 adapter before loaded transport',
        'No GPU/Shipping/real berth or safe ship switching yet'],
    authorNext=ref(E/'claude-prompt.txt'),installed=False,gpuVerified=False,playableShip=False,
    authorValidationFlagsUnchanged=True,productionSourceUnchanged=True,desktop=448,editor=448,
    personalSaveAccessed=False,unityChanged=False,noWindowsOrInput=True,noBackgroundTests=True,
    images=read(E/'figures/index.json'),cleanupBytes=cleanup['bytes'])
write(E/'review.json',review);receipt=LAB/'Docs/ArtContracts/ART-SHIP-C03-mechanisms-main454-review.json';write(receipt,review)
contract=LAB/'Docs/ArtContracts/ART-SHIP-C03-mechanisms-repair-main454.json'
write(contract,dict(task='MAIN454',basedOn=ref(LAB/'Docs/ArtContracts/ART-SHIP-C03-mechanisms-main452.json'),review=ref(receipt),
    work='source-p1-mechanisms-r1',delivery='candidate-p1-mechanisms-r1',repairs=repairs,
    backup='transfer-sequence.json: existing mechanism pose dependencies only, no new geometry or gameplay timings',
    preserve=['closed silhouette','all 18 new gear/ramp meshes except Nose_DoorA/B','all paths and joint pivots','walkable interior and deck','concept/P0/P1 frozen files'],
    budget=dict(changedFbxMax=3,newTextures=0,maxCpuDiagnosticImages=2,attempts=2),
    stopWhen='Two bounded attempts cannot meet target; report exact residual geometry before expanding scope'))
registry=LAB/'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--candidate-p1-mechanisms.json';row=read(registry)
row.update(engineeringReceipt=str(receipt),engineeringReceiptSha=sha(receipt),engineeringStatus='partial, E454-01/02 required; no install');write(registry,row)
block=f'''## MAIN454 · 雪鸮起落架与货梯机构增量（Codex，2026-11-11，部分通过、两项返修）

复用MAIN453通路与P0未改资源，只导入19新FBX到Inspection454/C03P1并跨进程重开。槽位/两UV/绕序/法线通过，位置最大差0.000152588cm。31件组合场景已接三级父子运动，原生顶点对作者shipSpace最大差0.0000168cm；三腿盘面水平、不低于地面。坡边和货梯端点联锁可用，展开坡边时拒绝移动平台。

实际阻断：E454-01 P0的SM_C03_Interior/inner_liner仍完整，穿过三腿；源三角裁交复核，不是仅碰撞代理误差。E454-02前接地盘在t=.72起碰两门内面，源三角在.72–.75也交叠（|Y|约50.896..51.001）。仅修下部局部内衬和前门内面；不缩接地盘、不改运动/轮廓。明确三件FBX边界见ART-SHIP-C03-mechanisms-repair-main454.json。Claude提示词已先在聊天给出；备用为现有货梯/坡边姿态顺序表，不新造美术或时长。

现装搬运车38个接触网格通过三坡边双向原生贴地试件：前/后最大倾角5.080°、轮底差0.0315cm，地面3.468°/0.0147cm，车体无阻挡。当前正式搬运车只有平移，试件的俯仰/横滚仍需接进C03装卸；未验载货全队列，不冒称雪鸮已可玩。首次测试复杂查询漏掉只有简单凸体的坡边/门，已改正查询模式并留原失败证据，未放宽断言。工程甲板10cm与作者假设一致，灰模不追加真实载荷模拟。

证据Vessel454/review.json及两份native-current，2张CPU诊断非游戏实拍。原生宿主均已恢复，零窗口/端点，不占GPU/键鼠，不访问个人存档，Unity与作者冻结包保持。清理{int(cleanup['bytes'])}字节同SHA重复构建备份，唯一证据/资产与MAIN446回退保留。桌面/编辑器仍448，本轮不发布有机构干涉的雪鸮。下一工程为C03搬运车调姿/时序及机器人船型路径，待作者三件补包后只复测相交位置；无需重跑旧UI或已验舱内路线。

'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN454 · 雪鸮起落架与货梯机构增量','## MAIN453 · 雪鸮舱内碰撞与真实行走验证',block)
insert_before(LAB/'Docs/总体策划.md','**MAIN453当前状态','''**MAIN454当前状态（2026-11-11）**：C03新机构19件原生导入/父子变换通过，实际搬运车坡边试件通过；完整机构验收被旧内衬与前架两扇门局部交叠阻断，已限定三件FBX返修。工程继续装卸调姿/时序与船型机器人路径，不能发布可玩雪鸮。桌面/编辑器448保持。

''',identity='**MAIN454当前状态')
print(dict(task='MAIN454',status='partial',repairs=[x['id'] for x in repairs],receipt=str(receipt),cleanupBytes=cleanup['bytes']))
