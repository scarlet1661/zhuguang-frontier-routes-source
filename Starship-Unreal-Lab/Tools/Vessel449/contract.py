"""Write the already announced C03 greybox task; targeted shared Markdown only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel449'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import write,sha
from Workflow.shared_markdown import insert_before

sources=[
 'Starship-Interior/artifacts/ship-concepts/snowowl-c03-v2/c03_hull.py',
 'Starship-Interior/artifacts/ship-concepts/snowowl-c03-v2/work/build-v2.1.json',
 'Starship-Interior/artifacts/ship-concepts/snowowl-c03-v2/README.md',
 'Starship-Interior/artifacts/gameplay-art/ART-FUT-SHIP-7A-layout/staging/README.md',
 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCargo.cpp',
 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCargoPresentation.cpp',
 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp',
 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerEngineerPawn.cpp',
]
contract=dict(task='MAIN449',id='ART-SHIP-C03-greybox',stage='engineering-greybox-p0',
    root='Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1',
    sourceDirectory='source-p0',deliveryDirectory='staging-p0',
    purpose='Second ownable ship prerequisite for fixed-type commissioned construction; preserve approved C03 v2.1 silhouette.',
    prototypeOnly=True,finalGameplayDimensions=False,installed=False,unrealVerified=False,gpuVerified=False,
    references=[dict(path=p,sha256=sha(ROOT/p)) for p in sources],
    noRework='Reuse author read-only v2.1 measurements already started before this file appeared. Do not repeat concept selection.',
    coordinates=dict(units='cm',ueAxes='+X forward / +Y starboard / +Z up',
        sourceAxes='concept metres: X starboard, Y forward, Z up',
        conceptToUE='100 * (source.y, source.x, source.z)',
        origin='Retain concept origin, not bounding-box recentering',
        nativeFbx='Use established unit-scale1 FBX pipeline. Deliver three axis witness points and complete node/global transforms. Native importer absorbs axis conversion; assembly positions are final UE cm, converted once.'),
    envelope=dict(conceptFlightBoundsUECm=dict(min=[-1688,-597.7,-130],max=[1200,597.7,455]),
        originOfNumbers='work/build-v2.1.json; source report, author remeasure must distinguish hull/gear/doors',
        closedNoGrowth=True,groundConceptCm=-260,deckConceptCm=-30,
        openMechanisms='Report expanded extents and sampled sweeps independently; no claim of approved landing or port clearance',
        prohibited=['new radiator wings','external engine pods','new hull silhouette','K01 front joined to new aft']),
    cargo=dict(prototypeUnits=32,bays=[dict(id=f'cold_{i+1}',units=8) for i in range(4)],
        arrangement='One longitudinal row of four FIXED insulated compartments. Right-hand service faces all connect to starboard aisle. Two existing port hatches feed a continuous internal transfer aisle; transport standard cases/pallets, not complete 2.4m-tall containers.',
        circuits='Reserve two reachable cooling-service blocks, each serving two adjacent bays. This is spatial provision, not approved redundancy gameplay.',
        unitMeaning='U is existing abstract packing capacity, not cubic metres, mass or one giant container.',
        standardPayload='Existing S1 and L4 plus existing 8U pallet. WayfarerCargo::Profile and CargoPresentation::Visual remain size authorities.',
        planningEnvelopeCm=dict(width=180,length=200,height=200),
        planningEnvelopeStatus='Conservative design allowance for transfer path, NOT a measured whole-rover sweep. Author must report any existing rover part outside it; engineering validates real assembly.',
        hatchCount=2,hatchConceptCentersForeAftCm=[-760,-390],hatchLongitudinalClearCm=290,
        hatchModification='Allow lower sill from z=+5cm to existing deck z=-30cm, preserve upper z=205cm and external contour; nominal aperture235cm, require measured unobstructed height>=220cm. If frame/closed silhouette cannot comply, report blocker before enlarging hull.',
        surfaceLoading='One self-contained port lift connected to transfer aisle; platform clear footprint>=200x220cm, deck-to-ground travel230cm as design start. Stow within existing closed silhouette. Second hatch remains accessible; do not assume a station crane.',
        gates='Load only landed/docked, craft stationary, cargo gate open, lift supported and aisle clear; block departure until lift/gates stowed. Engineering implements timing/transactions.'),
    access=dict(playerCapsuleCm=dict(radius=32,halfHeight=89),robotCapsuleCm=dict(radius=32,halfHeight=89),
        mainAisleMinimumCm=100,serviceAisleTargetCm=146,doorClearMinimumCm=[100,205],
        role='One player and one engineer robot, not two simultaneous passing lanes. Keep separate accessible parking and service positions.',
        route='Starboard airlock -> pilot seat -> maintenance aisle -> all four service faces -> aft cooling/drive inspection. Do not add survival simulation.',
        boarding='Retain starboard front airlock, self boarding stair/ladder and tricycle gear; verify endpoints, pitch, support, full sweep. Existing 38deg and3.3m are concept references, not verified clearance.',
        firstInterior='Only walkable deck/walls, seat, three instrument planes, cooling blocks, repair/parts placeholders and robot parking. Reuse approved equipment dimensions; no furnished living area this milestone.'),
    delivery=dict(meshBudgetTriangles=25000,materialsMax=6,newTextures=0,lod='LOD0 only at this milestone; no premature decorative LOD set',
        files=['README.md','manifest.json','SHA256SUMS.txt','FILELIST.txt','editable blend and generator source','fbx/ independent hull, deck, interior blockers, cargo doors/lift, airlock/stair, landing gear, cooling blocks','data/assembly.json','data/markers.json','data/mechanisms.json','data/collision-proposal.json','reports/geometry.json','reports/access-and-transfer.json'],
        requiredMarkers=['pilot_seat','pilot_camera','instrument_0','instrument_1','instrument_2','airlock_inside','airlock_outside','robot_home','repair_cooling_a','repair_cooling_b','repair_drive_left','repair_drive_right','parts_store','cargo_bay_1..4','cargo_lift_deck','cargo_lift_ground','thrust_left','thrust_right'],
        mechanismFields=['stable id','parent id','pivotUECm','axisUE','rest transform','normalized0..1 endpoint transforms','moving parts','closed/open bounds','sampled minimum clearance; sample resolution stated'],
        collision='Proposal boxes/convex pieces separated by hull/interior/moving mechanism. NoCollision on graphics. Do not seal doors or aisle with one bounding hull box. Engineering creates actual collision.',
        images='At most4 CPU inspection boards: whole ship, cutaway/access, landed cargo, boarding. No long video, no GPU. Label CPU/design.',
        authorsChecks='Units, axes, outward normals, finite geometry, intended closed pieces, slots, pivot assembly, cargo route, player/robot access, mechanism sweeps. Do not rerun unrelated frozen package suites.'),
    backup='Same candidate: two cooling service block accessibility + existing material reuse table. No new UI or duplicate package.',
    stop='Two bounded attempts or necessary change to external silhouette/hatch count: stop the affected portion and report exact geometry conflict. Deliver completed independent portions; no multi-hour render wait.',
    undecidedEngineering=['final32U capacity and cold reliability balance','speed/mass/CG/support limits','construction bill/fee/duration','safe port and switching transaction','thermal values and equipment simulation'],
    protection='Never modify frozen author packages, production Unreal/Unity, saves or current desktop. Use resource-budget background launcher; keep source and unique evidence, clean regenerable temporary outputs.')
out=LAB/'Docs/ArtContracts/ART-SHIP-C03-greybox-main449.json';write(out,contract)
prompt='''先读 ArtRequests MAIN449 与 Docs/ArtContracts/ART-SHIP-C03-greybox-main449.json。你已开始的 v2.1 只读测量直接复用，不重做。主任务：雪鸮 C-03 可操作工程灰模，交 ART-SHIP-C03-playable-v1/staging-p0，源 source-p0；保留已确认轮廓、两扇左舷货门、右舷气闸、固定散热与嵌入式推进。四个固定冷藏货位各暂按8U，运标准箱/托盘，不运整个大冷柜；右侧检修通道通到每个检修面，左侧内部转运道连接两货门和自带落地货梯。按契约的现装货物来源、保守通道检查体、角色胶囊核通路；货门只许下沿降至原甲板，不扩外形。交分件FBX、可编辑源、装配、轴向见证、挂点、机构0..1与扫掠、碰撞提案和四张以内低成本CPU检视图。仅灰模LOD0≤25k三角、≤6槽、不做新纹理或生活区精装。备用：同包两组冷却设备检修空间与材质复用表。最终容量/船速/价格/质量/冷链收益由工程定，不写游戏规则。两次尝试仍冲突就给文件/指标/所需改动，别强塞、长渲或重复出包。后台限资源，保留源与唯一证据，清理可再生临时物；冻结包、Unreal、Unity和存档不动。UI16已发布448，无返修。N374-01不扩入本轮。'''
E.mkdir(parents=True,exist_ok=True);(E/'claude-prompt.txt').write_bytes(prompt.encode())
block='''## MAIN449 · 固定船型建造前置：雪鸮工程灰模与船型货位接口（Codex，2026-11-11，进行中）

上轮有效工程增量为MAIN448制造/模型预览正式发布；随后只确认图片偏好，没有新增开发。本轮已核对448安装回执和源码，桌面/编辑器仍448。总体目标继续到固定船型委托建造，不重磨已通过的制造界面。

给Claude（已先在聊天告知完整范围）：按 ART-SHIP-C03-greybox-main449.json 做雪鸮C-03 v2.1可操作工程灰模，source-p0/staging-p0另目录；已开始的只读尺寸/货门测量直接沿用。保留连续轮廓、猫头鹰眼、固定散热和嵌入式双主推进。原2×4整柜布局存在货口净高与外排维修问题，改为一排四个固定冷藏货位（试件4×8U），标准箱/托盘经内部通道、两左舷货门与自带货梯进出；右侧维修通路和气闸登船、三点架分别核净空。32U、保守转运体和概念地面只用于工程小样，不冒称最终能力/实机通过。不得扩大外轮廓或改货门数量来掩盖冲突。

最小交付为分件厘米FBX、可编辑灰模、装配/挂点/机构端点与扫掠/碰撞提案；LOD0≤25k三角、≤6槽、不新做贴图；最多四张CPU检视图，无长片。备用同包冷却设备检修空间与材质复用表。两次尝试仍冲突给具体缺口。完整提示词 Vessel449/claude-prompt.txt；作者包不写正式工程、存档或Unity。

工程在Tools/Vessel449隔离候选建立稳定船型定义与按船型规划货位；先对照已发布红隼五货位结果，解除新船必须复用五个位置/上层索引的限制。未开启购船、换船或写新存档；价格、建造工期、泊位/实际扫掠、第二船模型接入尚待后续。验证结果后补本段；个人档不读取，已发布448保持。

'''
for path in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
 insert_before(path,'## MAIN448 ·',block,identity='## MAIN449 ·')
insert_before(LAB/'Docs/美术资源与优化清单.md','MAIN445当前作者任务：',
 'MAIN449当前作者任务：UI16制造已随MAIN448发布，无作者返修。现按 ART-SHIP-C03-greybox-main449.json 制作已确认雪鸮v2.1的可操作工程灰模；备用为同包冷却设备检修空间与材质复用表。工程尺度、接口与停止条件见契约，原概念测量可复用。下面“当前任务”条目均为历史，不据此重开已完成内容。',identity='MAIN449当前作者任务：')
print(str(out));print(sha(out));print('MAIN449 inserted in ArtRequests and shared log; frozen sources unchanged.')
