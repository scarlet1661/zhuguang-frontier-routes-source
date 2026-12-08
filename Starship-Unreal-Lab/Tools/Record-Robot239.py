"""Record the bounded MAIN239 result, keeping frozen author packages unchanged."""
import importlib, json, shutil
from pathlib import Path

V = importlib.import_module('Verify-Robot239')
L, O = V.LAB, V.OUT
read, write, sha = V.read, V.write, V.sha
V.guard()
native = read(O/'20261030-124551-85e1e516/reload-result.json')
runtime = read(O/'runtime-20261030-125602-b3bfa1da/engineer-runtime-verification.json')
robot = runtime['robot239']
gate_path = max((L/'Automation/Evidence/FramePacing').glob('gpu-gate-20261030-*.json'), key=lambda p:p.stat().st_mtime)
gate = read(gate_path)
assert native['passed'] and gate['state']=='deferred-player-active'
assert len([c for c in robot['checks'] if not c['passed']]) == 2
cleanup = read(L/'Automation/Evidence/Cleanup-20261030-131247-797/result.json')
assert cleanup['state']=='completed'
review = dict(
    task='MAIN239', date='2026-10-30', package=str(V.ART), packageManifestSha256=V.HASH,
    files=48, hashes=47, authorPackageUnchanged=True,
    verdict='native-import-passed; cabin-fit-blocked; GPU-deferred; not-installed',
    nativeImportVerified=True, gpuVerified=False, installed=False, desktopChanged=False,
    authorFlagsUnchanged=True, personalSaveAccessed=False, unityChanged=False,
    authorChecks=dict(passed=15,total=15, evidence='author-check.json', timing='Before the Codex adapter correction; later reference SHA drift is not an author-package failure.'),
    independentFbxChecks=dict(passed=15,total=15,evidence='cpu-review.json'),
    native=dict(passed=40,total=40,evidence='20261030-124551-85e1e516/reload-result.json',
        skeletonBones=21, skeletonShared=True, addedArmatureBone=False, rootIdentity=True,
        greyBindingEqual=True, triangles=[18568,10084,4152], materials=['MI_RobotA_Shell','MI_RobotA_Dark'],
        settings='BaseColor sRGB; DirectX normal/ORM linear; opaque one-sided; no added physics',
        warnings='No invalid bind-pose warning. Two optional LOD filename pattern warnings; explicit LOD import and render-buffer counts passed.',
        resolvedToolErrors=['Material-slot UStruct copy assignment corrected','Optional Python lod_info property read removed; reopened saved assets independently']),
    runtime=dict(evidence='runtime-20261030-125602-b3bfa1da/engineer-runtime-verification.json',
        robotChecksPassed=21,robotChecksTotal=23, originalFlowChecksPassed=58,originalFlowChecksTotal=59,
        originalFlowFailure='Only the nested robot cabin-fit result failed; recruitment/repair/reload checks passed.',
        foldSamplesPerLOD=121,foldSpeedPerSecond=.5,readyHeightCm=153.6,foldedHeightCm=119.1,
        movedFrames=robot['movementFrames'],routeDestinationsCm=[[520,0,0],[200,-80,0],[-800,0,0],[200,-80,0]],
        movedUsingExistingMover=True, capsulesAndPathsChanged=False,
        codeFix='MAIN238 wheel-contact centres corrected from bone axle offsets to tyre centres (x/y ±13cm); retain actual displacement/yaw-driven wheel phase and 47.89cm/s.',
        compilationPassed=True, codeInstalled=False),
    blockers=[
        dict(id='E239-ENG01',owner='Codex',file='Private/WayfarerRobotVisualAudit.cpp (actual cabin visual support)',
             problem='Existing mover support plane differs from visible floor/pressure plate surfaces.',
             maxMeasuredPenetrationCm=robot['maxFloorPenetrationCm'],maxMeasuredGapCm=robot['maxVisualGapCm'],
             examples=robot['visualFloorIssues'][:8],
             required='Robot-specific, verified support/clearance solution. Re-test all four tyre contacts along real routes; provisional integration criterion penetration<=0.5cm, no obvious floating. Do not globally lift the robot or change player collisions to hide the issue.'),
        dict(id='E239-ENG02',owner='Codex',file='part_02330__Replaces_n00880 / existing standby placement',
             homeFeetCm=[200,-80,1],firstFoldHit=robot['homeSweepHits'][0],
             problem='At F≈0.8167, stowing wheel vertices cross a visible inspection-cover edge.',
             required='Verify a safe home pose and actual robot sweep/stop/reverse. No swept intersection; preserve existing access and navigation. Do not shrink tyres or change the frozen rig.')],
    authorBlockingRevisions=[],
    gpu=dict(state='deferred-player-active',gateEvidence=str(gate_path),playerActivity=gate['playerActivity'],
             clientLaunched=False,plannedViews=35,verifiedViews=0, plannedResolution=[1920,1080],
             remaining=['three LODs full fold/scan/hold/reverse cycles','automatic 0/1/2 transition','actual cabin movement and wheel appearance','materials/normals/lighting'],
             resumeTool='Tools/Resume-Robot239Gpu.py'),
    candidate=dict(receipt='runtime-package-verification.json',testOnly=True,desktopEligible=False,
                   buildPassed=True,containerInspectionPassed=True,asInvokerManifest=True),
    limitations=['CPU sweep checks sampled vertex trajectories, not full edge/face continuous collision or initial-overlap proof.',
                 'Original capsule route reaching a destination does not prove visual wheel clearance.',
                 'Automatic LOD thresholds 1/.5/.22 are inspection candidates, not an accepted gameplay setting.',
                 'No new gameplay screenshot or full-cycle GPU conclusion because player was active.'],
    cleanup=dict(evidence='Automation/Evidence/Cleanup-20261030-131247-797/result.json',bytesRemoved=cleanup['bytesRemoved'],
                 preserved='Source, imported assets, binaries, immutable candidate, test evidence, Unity and saves'))
write(O/'review.json',review)
write(L/'Docs/ArtContracts/ART-GP-006-ROBOT-P1-main239-review.json',review)
shutil.copy2(gate_path,O/'gpu-deferred.json')

contract = dict(id='ART-UI-04-P0',task='MAIN239',phase='stage4-preparation-only',
    purpose='首次自卫遭遇的完整信息分工与体验原型；复用GP007/008/009，补齐流程，不再量产同义图标或新船。',
    delivery='Starship-Interior/artifacts/gameplay-art/ART-UI-04-encounter-guidance-proposal/staging-p0',
    references=['Docs/总体策划.md 第7节与阶段4','Docs/ArtContracts/ART-GP-009-encounter-hud-v1.json','Docs/ArtRequests.md MAIN239'],
    scope=['发现/受威胁','识别目标与方向','自卫或脱离的意图反馈','组件受损与维修衔接','丢失目标/结果未确认','脱离后的恢复与货运衔接'],
    statusRule='上述是待设计流程，不宣称现有运行时已实现。每项区分现装/候选/缺接口，缺失字段键为null；不擅自定义行为、数值或新操作。',
    mustDeliver=['每个状态的信息归属和触发/结束/抑制表','稳定ID短文案及字段来源/接口请求','现有GP007/008/009逐资源路径与SHA复用表','可编辑SVG及layout','4–6张完整流程CPU拼板，含1080p/720p/座舱可见带','只读检查器与反例、README、manifest、FILELIST、SHA256SUMS'],
    limits=['只做CPU方案，不改引擎或启用战斗','复用工业HUD与字体，关键内容一行动词加目标','HUD/驾驶舱屏/Tab不重复长段，未知动态值隐藏','暂停/终端/保存失败/未知状态须明确抑制普通建议','不添加锁定、导弹、血条规则、射程、伤害或报酬','不制作新飞船、炮塔、量子硬件、充电柜或维修接触动画','不改任何冻结包；无明确缺口不出新PNG','P0接口确认后才做正式绑定资源，不能用CPU样图冒充实机'],
    priority='明确作者阻断小修优先，随后立即本主方案；非阻断精修后排。',
    conceptOnly=True,unrealVerified=False,gpuVerified=False,installed=False)
write(L/'Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json',contract)

section = '''## MAIN239：机器人P1原生通过；舱内工程适配阻断，GPU暂缓；续派首次遭遇完整指引方案

回执：[机器人P1](ArtContracts/ART-GP-006-ROBOT-P1-main239-review.json)。原包48文件/47哈希和作者15/15、独立FBX15项、原生重开40项通过；同21骨绑定、两材质、三LOD实际面数正确。MAIN238轮速适配原先误把轴骨位置当轮胎中心，已在候选源码纠正为x/y±13cm，实际位移/偏航驱动通过；不是作者模型返修。原生LOD命名提示非阻断，不要求重出FBX。

真实舱内原路线可达，但存在两项**Codex工程阻断**：E239-ENG01轮胎对可视压板最大穿入4.00cm；E239-ENG02原待命位(200,-80,1)收起F≈0.8167时车轮扫到part_02330__Replaces_n00880盖板。不得抬整车、缩轮或改玩家碰撞掩盖。GPU启动前发现NIKKE运行，未启动客户端、未获实机结论；35图固定候选已封包且testOnly，未安装/发布。样本顶点扫掠不等于完整连续体积证明。冻包和三个作者false标记保持不变。清理已结束宿主可再生缓存10.313GiB，保留候选/源/证据。

**直接给Claude的连续提示词：**

先读本节、机器人P1回执及 `Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json`。机器人P1保持冻结；目前没有作者阻断返修，两处地面/收纳干涉由Codex处理工程适配，GPU因玩家游戏运行暂缓。不要改权重、机构、轮胎、骨架或单位，不重复出包。以后只对回执中明确归作者的阻断项另开版本定向修好，随后立即回到下面的主任务。

接下来主要工作是 **ART-UI-04-P0 首次自卫遭遇完整指引与信息方案**，把既有GP007拦截艇/识别图标、GP008战斗反馈和GP009遭遇HUD组织成完整流程，补齐玩法资源接手准备，不重画这三套资源。覆盖发现与受威胁、目标识别、自卫/脱离意图、组件受损、维修衔接、目标丢失与结果未确认、脱离后返回货运。只读现有代码和总体策划，每个状态标出现装/候选/缺接口；没有的运行字段写null并请求契约，不能自编伤害、锁定、导弹、射程、收费或新操作。这里授权的是下一阶段方案，尚未启用战斗。

交完整状态/信息归属表、稳定ID短文案、字段与接口缺口、逐路径SHA复用表、可编辑SVG/layout、4–6张有效CPU流程拼板和只读检查器；包含1080p/720p、座舱仪表可见带、终端/暂停/保存失败抑制。HUD只给即时决策，详细解释放Tab或日志，不三处重复、不用假读数。新目录 `ART-UI-04-encounter-guidance-proposal/staging-p0` 交README、source、reports、manifest/FILELIST/SHA256SUMS。无需新PNG就不生产；正式绑定等接口确认。审美由你主导，非阻断微调排在完整主方案后面。后台CPU、三标记false，不写Unreal/Unity/存档或任何冻结包，持续记录日志与具体改进建议，只清本轮已结束可再生缓存。

'''
p=L/'Docs/ArtRequests.md';s=p.read_text('utf-8-sig');assert '## MAIN239：机器人P1原生通过' not in s
head,rest=s.split('\n',1);p.write_text(head+'\n\n'+section+rest.lstrip('\n'),encoding='utf-8')

p=L.parent/'Starship-Interior/docs/并行开发.md';s=p.read_text('utf-8-sig')
start=s.index('## MAIN239 ·');end=s.index('\n## MAIN238',start)
entry='''## MAIN239 · 机器人P1原生通过；真实舱内适配阻断，GPU待空闲（2026-10-30）

先读Claude当日两条记录，E237-01沿MAIN238关闭结论；P1 af53778d…88f1原48文件/47哈希前后完全一致。作者15/15、独立FBX15项、原生重开40项通过，同21骨/绑定/两材质/三LOD；有效绑定姿势，无新增绑定错误。导入工具UStruct槽赋值与Python lod_info属性读取问题已修并独立重开，失败日志保留。

MAIN238接入侧轮胎接触中心误取轴骨位置，候选代码已改成x/y±13cm，28项接口检查与原真实移动/维修/重开通过。真实舱内机器人专项21/23：原四段路线可达，共1660移动帧；收展153.6→119.1cm及三LOD姿态正常。E239-ENG01可视压板与原支撑平面不一致，最大穿胎4.00cm；E239-ENG02原待命位收轮F≈0.8167扫到part_02330__Replaces_n00880盖板。两项归Codex工程适配，尚不要求Claude改模型。顶点轨迹采样有边/初始交叠局限，不能写完整安全扫掠通过。

隔离Shipping main239-r1封包/容器/普通令牌静态检查完成；GPU门禁发现NIKKE PID16904，客户端未启动，35图全周期/动态LOD/实际外观仍未验。候选testOnly、不安装、不更桌面；正式Content、DLL、配置及个人档/Unity不变，6个候选源码差异另有哈希记录。已清13个结束宿主缓存10.313GiB，源/资产/证据/候选保留。回执Docs/ArtContracts/ART-GP-006-ROBOT-P1-main239-review.json；证据Automation/Evidence/RobotP1239-20261030；固定续测Tools/Resume-Robot239Gpu.py，仍自动遵守玩家/GPU门禁，无后台轮询任务。

Claude：暂无作者阻断返修，机器人P1冻结；小阻断后立即主任务模板保留。下一主要方案ART-UI-04-P0首次自卫遭遇完整指引，复用GP007/008/009，接口缺口null，先CPU状态/信息/流程原型，不启用战斗、不重做资源；契约及完整提示词已写ArtRequests顶部。总体策划不改，正式绑定待接口确认。
'''
p.write_text(s[:start]+entry+s[end:],encoding='utf-8')

# Keep recovery history, but do not leave a resolved tool error as the active status.
p=O/'20261030-124551-85e1e516/status.json';s=read(p)
if s.get('error') and s['passed']:
    s['resolvedToolError']=s.pop('error');write(p,s)
# Restore the prior release pointers; the robot candidate stays independently resumable.
E=L/'Automation/Evidence'
for n in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):
    expected=O/('package-plan.json' if n=='runtime-package-plan.json' else n)
    assert (E/n).read_bytes()==expected.read_bytes(), 'Concurrent package pointer change'
    shutil.copy2(O/'package-before'/n,E/n)
auth=L/'Automation/shipping-acceptance-authorization.json';a=read(auth)
assert a['task']=='MAIN239' and not a['consumed']
a.update(consumed=True,state='deferred-player-active',clientLaunched=False)
write(auth,a);write(O/'gpu-authorization-last.json',a)
V.guard()
print('MAIN239 receipts, continuity log and Claude prompt recorded; prior package pointers restored.')
