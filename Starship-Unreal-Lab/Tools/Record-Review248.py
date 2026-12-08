"""Record the measured MAIN248 acceptance and bounded P1 handoff; no asset edits."""
from pathlib import Path
import json,hashlib

ROOT=Path(__file__).resolve().parents[2];LAB=ROOT/'Starship-Unreal-Lab';ART=ROOT/'Starship-Interior/artifacts/gameplay-art'
OUT=LAB/'Automation/Evidence/Deliveries248-20261030';DOC=LAB/'Docs/ArtContracts'
def J(p):return json.loads(p.read_text('utf-8-sig'))
def H(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def W(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def rel(p):return p.relative_to(ROOT).as_posix()
def evidence(n):return rel(OUT/n)

ui=ART/'ART-UI-04-encounter-guidance-v1';tur=ART/'ART-GP-010-K01-defense-grey-v1'
run=J(OUT/'native-run.json');native=Path(run['evidence']);ind=J(OUT/'turret-independent.json');bp=J(OUT/'turret-mechanism-broadphase.json')
assert run['passed'] and run['packageUnchanged'] and run['productionUnchanged']
assert J(OUT/'ui-independent.json')['passed'] and J(OUT/'turret-native-buffer-review.json')['passed']
expected=[(ui/'staging-p1-fix','20e4e555cfe7c8ab18b25b1334c9ced22bda774ef3c00bb2857d96450ee051b6','old-hashes-before.json'),
          (ui/'staging-p1-fix2','bcc330c7391b4b31d339c497e8f0b9b89970b9abb02f95bb4ecc20ad41efd0e0','ui-hashes-before.json'),
          (tur/'staging-p0','fa12e7e6da6d1b59d40d1e9bf28aa20a7b8ee94afe8b7f4a4acea02441ac9c96','turret-hashes-before.json')]
packages=[]
for p,h,snapshot in expected:
    assert H(p/'SHA256SUMS.txt')==h
    before=J(OUT/snapshot);after={x.relative_to(p).as_posix():H(x) for x in p.rglob('*') if x.is_file()}
    assert before==after,(p,'frozen package changed')
    packages.append(dict(path=rel(p),sha256=h,files=len(after),unchanged=True))
W(OUT/'frozen-final.json',dict(passed=True,packages=packages))

ui_receipt=dict(id='ART-UI-04-P1-fix2-MAIN248-review',date='2026-10-30',
    status='CPU-reference-accepted-E246-01-closed',packages=packages[:2],
    authorChecks=dict(passed=21,total=21,evidence=evidence('ui-author.json')),
    independent=dict(passed=26,total=26,evidence=evidence('ui-independent.json')),
    accepted=['四个不可用/未知来源探针均不产生日志、通知和短效。','恢复显式基线不补播；有效新事件一次、重复零次、水位不倒退。','原有14反例、四类hold解除和布局边界继续通过。'],
    closes=['E246-01'],repairs=[],
    olderFix='fix1保持历史结论和冻结，复用MAIN246已通过部分；不能把fix2修复追记为fix1已修好。后续接入以P1图文+fix1/fix2的明确SHA依赖为准。',
    engineBoundary='仅作者CPU参考模型与MAIN242契约对照通过；现装Read(Game)仍无权威遭遇源，未接入页面、未启用战斗、未验新Shipping画面。',
    unrealVerified=False,gpuVerified=False,installed=False,combatEnabled=False,desktopChanged=False,personalSaveAccessed=False,unityChanged=False)
ui_path=DOC/'ART-UI-04-encounter-guidance-main248-review.json';W(ui_path,ui_receipt)

repair=dict(id='E248-01',priority='blocking-before-gameplay-collision-install',
    files=['data/collision-proposal.json','source/碰撞覆盖检查器（新补包）','reports/collision-coverage.json（新补包）'],
    observed={'barrels':ind['collisionCoverage']['T2/barrels'],'baseT1':ind['collisionCoverage']['T1/base'],'baseT2':ind['collisionCoverage']['T2/base']},
    interpretation='45个重心格点/三角形，包含重复边点；数量不是未覆盖面积百分比。其余yaw/arm/carrier在此采样下未漏。炮管胶囊的球帽未包住端部整圈；底座碰撞只覆盖上段，不能凭船壳视觉网格推定下段已有实际碰撞。',
    required=['只补局部碰撞建议、检查器和证据，不动FBX/.blend/几何/轴心/机构。',
        'barrels在其本地坐标x=34..180 cm端部和整个周向必须被随动形状覆盖；不通过大幅拉长胶囊伸出可见外形蒙混通过。',
        'base_T1到z=-11.20 cm、base_T2到z=-35.25 cm的外表面需补随形代理；若声称由已有船壳碰撞覆盖，必须给出现装碰撞ID、变换、SHA和实际查询证据，否则补独立代理。',
        '所有源顶点、边和三角形重心格点（每边至少8分段）的未覆盖数为0，包含容差0.10 cm；最大外包络超出可见外形不超过0.50 cm，内部空腔代理须单列，不能用整炮塔大盒。',
        '每形状属于明确owner；T1/T2分别检查，S=0/.15/.3/.5/.62/1及停止反向后跟随同一完整父子层级；规则上限见MAIN248 P1契约。',
        '故意缩短炮管/漏掉底座的反向用例必须非零退出；冻结目录不能写报告。'],
    deliverTo=rel(tur/'staging-p0-collision-fix'),reuse='原staging-p0全部冻结，原FBX/.blend以路径+SHA引用，无需重出模型或整套预览。')

tur_receipt=dict(id='ART-GP-010-P0-MAIN248-review',date='2026-10-30',status='native-prototype-accepted-collision-proposal-repair-required',
    package=packages[2],authorChecks=dict(passed=23,total=23,evidence=evidence('turret-author.json')),
    independentGeometry=dict(passed=26,total=26,evidence=evidence('turret-independent.json')),
    nativeImport=dict(passed=True,importChecks=50,reloadChecks=49,files=6,hierarchies=2,posesPerSite=11,
        evidence=rel(native),buffers=evidence('turret-native-buffer-review.json'),
        maxVertexErrorCm=max(x['maxVertexErrorCm'] for x in J(OUT/'turret-native-buffer-review.json')['checks']),
        notes=['原生缩放1、厘米包络、三角数、使用的槽名、父子层级、带符号轴与随动炮口通过，保存后重开同样通过。',
            'arm的未使用Dark槽被导入器剔除，按实际使用槽名绑定即可；不是美术返修。','原生三角对应关系和法线方向与源一致；不等于GPU外观已验。','仅隔离候选保存灰材质/无碰撞资源，没有安装正式工程。']),
    antenna=[c for c in ind['checks'] if 'antenna' in c['name']],
    mechanismScope=dict(evidence=evidence('turret-mechanism-broadphase.json'),freshNativeFullGameSweep=False,continuousSweep=False,
        summary='按当前SourceData的159登船件、120货梯件、25舱门件，复用101档oracle及门线性端点，与2116炮塔姿态的AABB并集检查分离；只是有界CPU预筛，不是完整G5签字。',
        pending=bp['pending']),
    repairs=[repair],engineeringPending=['D5尾流/热区','D7承力、安装和检修','完整G5原生运动扫掠与已替换件对应','供弹/供能、驱动与线缆包络','最终射界、口径和实机视野'],
    prototypeOnly=True,finalGameplayDimensions=False,unrealVerified=False,gpuVerified=False,installed=False,
    flagsPolicy='按用户要求作者与本轮整体三个标记保持false；局部原生通过单列在nativeImport，不能把P0当正式可安装炮塔。',
    desktopChanged=False,unityChanged=False,personalSaveAccessed=False,productionUnchanged=True)
tur_path=DOC/'ART-GP-010-K01-defense-main248-review.json';W(tur_path,tur_receipt)

roles={'armour':('mat_0239','HullPaint'),'structure':('mat_0237','HullGraphite'),'machined':('mat_0238','TrimSteel'),'recess':('mat_0230','Seals')}
materials={}
for slot,(mid,name) in roles.items():
    f=LAB/('Content/Wayfarer/Materials/Instances/MI_'+mid+'.uasset');assert f.exists()
    materials[slot]=dict(existingName=name,asset='/Game/Wayfarer/Materials/Instances/MI_'+mid,sourceHash=H(f))
prep=tur/'prep-p1';parts=J(prep/'parts-materials.json');held=[x['shell'] for x in parts['parts'] if x['heldBy']];assert len(held)==12
contract=dict(id='ART-GP-010-K01-defense-P1-main248',date='2026-10-30',prototypeOnly=True,finalGameplayDimensions=False,
    unrealVerified=False,gpuVerified=False,installed=False,
    basis={rel(tur_path):H(tur_path),rel(tur/'staging-p0/SHA256SUMS.txt'):H(tur/'staging-p0/SHA256SUMS.txt'),**{rel(p):H(p) for p in prep.glob('*.json')},rel(prep/'README.md'):H(prep/'README.md')},
    materialDecision=dict(decision='复用K-01；本轮不新做2048贴图组',slots=materials,
        hazard=dict(existingAsset='/Game/Wayfarer/Materials/Instances/MI_mat_0242',role='SafetyOrange',policy='可选少量警示贴花；原MI不是已批准的贴花材质，不能直接假定DeferredDecal可用。新贴花适配由Codex处理，Claude只交定位/设计，不增加本轮不透明几何槽。'),
        restrictions=['四个不透明单面槽，按语义名称绑定；不用WorldGridMaterial，不改现有MI。','Seals用于橡胶、密封及候选炮膛遮光，不能据此认定炮管本体是橡胶。','CPU样板只用于审美候选；Unreal光照下仍需GPU验收。']),
    G1=dict(status='planned-contract-not-implemented',namespace='turret.presentation',
        fields={'available':'bool；权威源存在才true，缺失false','epoch':'string|null；来自未来遭遇生产者，缺失隐藏',
            'turretId':'string|null；稳定本船炮塔实例ID','site':'T1|T2|null；候选主位T2',
            'phase':'stowed|deploying|ready|stowing|held|unavailable',
            'stowS':'float|null；[0,1]，0展开/1收纳',
            'yawDeg':'float|null；父坐标FRotator yaw，+Z，候选[-175,175]',
            'armDeg':'float|null；父坐标FRotator pitch，[0,90]',
            'carrierPitchDeg':'float|null；父坐标FRotator pitch，[-90,75]，不是世界炮口仰角',
            'holdReason':'与IF-32权威输出同源；未知也冻结'},
        source='未来Codex炮塔/遭遇后端一次提供一致的S和三个关节角，Claude不从defend意图推演开火或展开。phase与S矛盾则拒绝，不填固定姿态。',
        refresh='只读每模拟帧快照；显示帧只能在同epoch有效快照间插值，不驱动伤害/存档。',
        mapping='严格复用P0单S分段映射；开始收纳时锁存yaw/elevation；S<=.3复中，S>.3 arm上折、carrierPitch=-arm；停止/反向沿原路径，无输入目标追踪跳变。',
        sign='UE FRotator的正Pitch使局部+X朝+Z；不可把通用右手+Y四元数直接当同一符号。Python显式传pitch/yaw/roll。',
        holds='暂停、终端/模态、只读、保存失败或未知来源均冻结姿态和短效。恢复从当前权威快照续行，不按墙钟补进度。读档先baseline，不补播开火。',
        persistence='本契约不增加存档字段或操作；游戏后端接入另验旧档。动作速度及攻击数值暂不冻结。'),
    G2=dict(status='planned-additive-event-not-implemented',kind='ownTurretFired',
        relationship='本船开火专用新增事件，既有IF-35 targetFired/ownHit/targetDisabled和MAIN241冻结契约不改。',
        payload={'eventId':'{epoch:string,sequence:uint64}','sourceActorId':'实际本船ID','turretId':'稳定炮塔ID','muzzleId':'muzzle_l|muzzle_r','effectId':'GP008已批准muzzle/tracer ID','positionCm':'实际发射瞬间UE世界cm','directionUE':'实际发射方向单位向量'},
        delivery='只在后端实际提交射击后发一次；不根据意图、动画循环、按钮点击或计时器虚构事件。以已提交水位和epoch去重；暂停消费/恢复baseline不补播。缺字段或方向无效拒绝。',
        socket='炮口绑定barrels部件插槽；位置/朝向由完整父子变换求得，不能固化世界位置。',
        enabled=False),
    G3=dict(preferredCandidate='T2',alternative='T1',finalInstallationApproved=False,
        reason='T2作为下一轮制作与隔离工程主位，避免把T1天线9.3 cm近距当成宽裕空间；T1保留对照。D5/D7及真实视野未验，不能写成最终安装位置。',
        sites=J(tur/'staging-p0/data/sites.json'),constraints='只做一套炮塔机构，共用yaw/arm/carrier/barrels；底座适配分T1/T2，不挪船壳天线或热件。'),
    G4=dict(lodCount=3,totalTrianglesPerAssembledTurret=[12000,6000,2400],opaqueMaterialSlotsMax=4,
        scope='上限含所选底座和所有运动件；小件可复用同一LOD，不能为凑面数细分。未解锁12壳体保持P0几何，不先细化或减面。',
        pivots='部件ID、父子、轴心、带符号角、单位/轴向、S意义和炮口名不改；正常视距识别优先，远LOD阈值由Codex实机决定。',
        collision={'maxShapesPerSelectedSite':24,'maxConvexVerticesPerShape':64,'default':'QueryOnly','objectType':'WorldDynamic','response':{'Visibility':'Block','Pawn':'Ignore','Camera':'Ignore','otherChannels':'Ignore'},
            'physicsSimulation':False,'generateOverlapEvents':False,'newProjectChannels':False,
            'policy':'此为隔离查询候选配置，不替换船壳角色碰撞；完整碰撞后端另验。自身发射显式忽略owner，不能让呈现代理决定伤害。只交随动简单形状数据，不导出自动UCX/PhysicsAsset或complex-as-simple。'}),
    G5=dict(status='partial-CPU-preflight-native-continuous-pending',evidence=evidence('turret-mechanism-broadphase.json'),
        scope='101档已有登船/货梯oracle、门端点、2116炮塔姿态AABB并集已分离；不是新的原生全游戏扫掠。',
        nextOwner='Codex',remaining=bp['pending'],artAction='无需重做机构或挪门梯。碰撞补包后用真实完整关卡/合成档复测，未通过不安装。'),
    engineeringDecisions={'D7':'待Codex验证真实安装结构/受力连接和检修通路；随形底座与船壳留缝不视为承力通过，不新增穿舱孔或支撑。',
        'D5':'缺权威尾流/热区；保留未验证，不虚构热安全距离或新散热件。',
        'cable':'暂保留P0有限±175度转向，不新增无限旋转/滑环；真实线束通路和余量未定，相关壳体保留。',
        'actuator':'保留既有三运动关节，电驱仅作为候选设计意图；体积/安装未定，不先制作驱动壳。',
        'feed':'供弹或供能未决；不加弹链、弹药舱、电容口或新玩法读数。',
        'calibre':'保留P0炮管外形用于候选，不把当前孔径/长度转换为口径或战斗数值。',
        'arc':'候选运动极限不等于射界；T1天线和C2/A2/A2f、船壳遮挡须由实际射线/安全禁射验证。'},
    heldShells=held,
    nextMajorWork=dict(id='ART-GP-010-P1-A',kind='炮塔正式资源生产链与材质候选，非最终完整精模',
        workspace=rel(tur/'source-p1'),deliverTo=rel(tur/'staging-p1-material'),
        doNow=['先完成E248-01小碰撞补包；不重做UI或冻结P0。','立即用prep-p1接可编辑P1工程、四角色材质映射、可复用装配/挂点和自动导出检查链。',
            '12个待工程壳体几何逐点保留；只允许材质分配/非破坏生成准备。唯一无heldBy的barrel_rest可在原包络内作必要倒角，原轴心/碰撞意图不变。',
            '完成3LOD输出结构与稳定引用检查，受限壳体三档可复用P0，清楚标注未完成精模，不能拿复用件冒充已完成三档美术。',
            '交T2主位与T1对照的收纳/展开CPU材质样板、生成器、绑定表、待解锁清单与只读失败停止检查。'],
        doNot=['不为等待D5/D7凭空补机构外壳。','不把准备清单打成最终精模；不重复UI图文、不做未要求的贴图磨损细节。','不直接写Unreal/Unity/存档，不改冻结包或开启战斗。']),
    packagesFrozen=True)
contract_path=DOC/'ART-GP-010-K01-defense-P1-main248.json';W(contract_path,contract)

prompt='''先读 Starship-Unreal-Lab/Docs/ArtRequests.md 顶部 MAIN248，以及 Docs/ArtContracts/ART-UI-04-encounter-guidance-main248-review.json、ART-GP-010-K01-defense-main248-review.json、ART-GP-010-K01-defense-P1-main248.json。UI fix2 已通过CPU独立复核，E246-01关闭，不重画、不重出UI。

先做唯一阻断小返修 E248-01：只在新 staging-p0-collision-fix 补 data/collision-proposal.json、覆盖检查器和证据。修炮管端部胶囊漏覆盖，以及T1/T2底座下段代理缺失；具体局部范围、容差、反向用例见回执。原FBX、blend、轮廓、轴心、机构、挂点都不动，原包按SHA复用，禁止大盒或过长胶囊掩盖空隙。

小返修完成后立即继续主要项目 ART-GP-010-P1-A，不等我再次派工：复用prep-p1，建立T2优先的可编辑炮塔P1工程、K-01材质样板、分件导出和三LOD校验链。复用HullPaint mat_0239、HullGraphite mat_0237、TrimSteel mat_0238；密封/候选炮膛遮光用Seals mat_0230，SafetyOrange只作少量可选警示，不新做2K贴图组、不改现有引擎材质。保持工业感和现有机构识别。

严格按MAIN248的G1/G2只读姿态、暂停与开火事件接口设计资源；接口目前planned，不假装后端已实现。总面数上限12000/6000/2400、四个不透明材质槽，细小运动件可复用；P0的12个待工程壳体继续保持几何，不先细化或减面。先完成材质分配、稳定装配和可复用生成工具，只有无heldBy的barrel_rest可在原包络内做必要倒角。T2是工程优先候选，不是最终承力/热区/射界批准；T1保留。未定D5、D7、线缆、驱动、供弹供能和口径继续写待核，不能自造结论。

P1-A交至同项目新staging-p1-material：可编辑源、材质/分件/LOD映射、收纳与展开CPU对照、只读且失败停止检查器、README/manifest/FILELIST/SHA256SUMS及待解锁项。允许受限壳体三档复用P0，明确它们尚未精模完成。只修影响接口、碰撞或正常视距的阻断项，非阻断精修后排。保留存档、Unity备用、Claude源文件和所有冻结包；不直接覆盖Unreal、不启用战斗，三个验证标记仍false。持续记录共享日志与返修建议，只清本轮已结束可再生缓存。'''

p=LAB/'Docs/ArtRequests.md';s=p.read_bytes();head=b'# Claude '+ '美术需求与代码接口 · Unreal'.encode('utf-8')
assert b'MAIN248' not in s[:400]
line_end=s.index(b'\n')+1
entry=('\n## MAIN248：UI小修关闭；炮塔碰撞补齐后立即做P1材质与生产链（2026-10-30）\n\n'
    '[UI回执](ArtContracts/ART-UI-04-encounter-guidance-main248-review.json) · [炮塔工程回执](ArtContracts/ART-GP-010-K01-defense-main248-review.json) · [P1契约](ArtContracts/ART-GP-010-K01-defense-P1-main248.json)。\n\n'
    'fix2：作者21/21、独立26/26；P0：作者23/23、CPU26项、原生导入50/50与重开49/49，六件缓冲对比通过。只剩E248-01碰撞建议待补；G5完整原生扫掠、D5/D7和GPU仍待核。三个作者标记false不变，未安装/发布。\n\n**直接给Claude的连续提示词：**\n\n'+prompt+'\n\n').encode('utf-8')
p.write_bytes(s[:line_end]+entry+s[line_end:])

log=ROOT/'Starship-Interior/docs/并行开发.md';raw=log.read_bytes();line_end=raw.index(b'\n')+1
entry=('\n## MAIN248 完成回执 · 三冻结包验收及炮塔P1边界（Codex，2026-10-30）\n\n'
    '- 用户本轮：继续验UI fix/fix2与GP010 P0，并回答prep-p1；先给Claude提示词再执行。只读冻结包、CPU/NullRHI，无GPU/窗口/输入/UAC，不装正式工程或桌面。源码与个人档、Unity、Claude源未动。沿用原工作树与已有未提交改动，无新提交。\n'
    '- fix1 151文件保持冻结、复用MAIN246历史结论；fix2 157文件/156哈希、作者21/21和独立26/26通过，E246-01关闭。不可用/未知来源及恢复无补播均有原输入。未启用遭遇后端，不能把CPU参考通过称为实机。\n'
    '- GP010 53文件/52哈希一致；作者23/23、独立26项通过，T1天线9.3cm局部近距复核。新普通令牌NullRHI宿主20261030-185157-297dcbe9导入50/50、重开49/49；六FBX两层级、11姿态/位、槽名/轴向/炮口和原生缓冲一致。生产保护集合与冻结包未变。\n'
    '- E248-01仅碰撞建议：炮管端部球帽漏覆盖、T1/T2底座下段代理缺项。不是要求重塑模型；具体坐标/目标/反例见炮塔回执。门梯与货梯做101帧旧oracle/2116炮塔姿态CPU并集预筛，仍需实际全游戏运动、已替换件和连续扫掠验证。\n'
    '- prep回答已写P1契约：T2优先但不最终批准；复用四种K01材质，Seals=mat_0230；G1姿态/暂停及G2本船真实开火事件为planned；面数12000/6000/2400、≤4槽、≤24随动简单形状。D5/D7/线缆驱动/供能口径射界未定，12壳体保留P0几何。小补包后立即做P1-A材质、装配与生产链，不等下一轮派工，不重复UI精修。\n'
    '- 工具问题自记：首个隔离导入被沙箱DDC/Zen写权限阻断；改固定fallback并获普通执行权限后无UAC完成。第二次夹具错误把Python Rotator位置参数当成pitch/yaw，且把未用Dark槽误判；改命名参数/按使用槽名，原失败报告留存。后处理分类先把货梯算入登船组，发现空组后改为子组优先并加非空断言；不把空组当通过。作者资源未因此改动。\n'
    '- 证据：Starship-Unreal-Lab/Automation/Evidence/Deliveries248-20261030；回执/契约及连续Claude提示词见ArtRequests顶部。没有新实机画面，本轮CPU图不冒充游戏预览。正式桌面仍保留原版；GPU/真实玩法检查留待相应接入，不声称后台继续运行。\n\n').encode('utf-8')
log.write_bytes(raw[:line_end]+entry+raw[line_end:])
W(OUT/'diagnostic-notes.json',dict(owner='Codex verification fixtures, not Claude art',
    nativeFailedRuns=['20261030-184806-1a25694d','20261030-184912-835d1679'],
    fixes=['fixed DDC fallback and ordinary-token cache access','explicit unreal.Rotator keyword arguments','validate used material slots, not unused declared slots','freight descendant group before boarding ancestor, reject empty mechanism groups'],
    supersededBroadphase={'freightActors':0,'invalidNonfiniteBounds':True,'rejected':True},
    finalNativeRun=run['host'],noUac=True))
print(json.dumps(dict(written=[rel(ui_path),rel(tur_path),rel(contract_path)],frozen=True),ensure_ascii=False))
