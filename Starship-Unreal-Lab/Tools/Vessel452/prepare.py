"""Read-only author review, bounded next-stage contract and shared log entry."""
import json, math, sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]; ROOT=LAB.parent
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0'
E=LAB/'Automation/Evidence/Vessel452'
sys.path[:0]=[str(LAB/'Tools'),str(P/'source')]
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
import fbx_raw
H='285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6'
handoff=read(LAB/'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--staging-p0.json')
assert handoff['manifest']==H and sha(P/'SHA256SUMS.txt')==H
m=read(P/'manifest.json'); geom=read(P/'reports/geometry.json');access=read(P/'reports/access-and-transfer.json')
assert sha(ROOT/m['contract']['path'])==m['contract']['sha256']
assert sha(ROOT/m['concept']['hull'])==m['concept']['sha256']
rows={}
for name,item in m['fbx'].items():
    raw=fbx_raw.model_mesh(P/item['file'],name)
    xyz=[(x,-y,z) for x,y,z in raw['vertices']]
    assert all(math.isfinite(x) for v in xyz for x in v)
    bounds=[[min(v[k] for v in xyz) for k in range(3)],[max(v[k] for v in xyz) for k in range(3)]]
    error=max(abs(bounds[j][i]-item['boundsUECm'][key][i]) for j,key in enumerate(('min','max')) for i in range(3))
    assert error<=.02 and len(raw['uvs'])==2
    assert sum(len(t)-2 for t in raw['polygons'])==item['triangles']
    assert raw['materials']==item['slots']
    rows[name]=dict(triangles=item['triangles'],sourceBoundsCm=bounds,boundsErrorCm=error,slots=item['slots'],uvChannels=2)
mechanisms=read(P/'data/mechanisms.json')['mechanisms']
gears=[]
for mech in mechanisms:
    if not mech['id'].startswith('gear_'): continue
    name=mech['movingParts'][0]; raw=fbx_raw.model_mesh(P/'fbx'/f'{name}.fbx',name)
    transform=mech['partTransforms'][name]['t1']
    points=[(x,-y,z) for x,y,z in raw['vertices']]
    end=[[sum(transform[k][j]*v[j] for j in range(3))+transform[k][3] for k in range(3)] for v in points]
    lo=[min(p[i] for p in end) for i in range(3)];hi=[max(p[i] for p in end) for i in range(3)]
    expected=mech['bounds'][name]['endBounds']
    assert max(abs(v-expected[k][j]) for k,vs in [('min',lo),('max',hi)] for j,v in enumerate(vs))<.02
    gears.append(dict(id=mech['id'],endMinCm=lo,endMaxCm=hi,aboveDeckCm=hi[2]+30,
                      minimumSweepGroundIntrusionCm=max(0,-260-next(iter(mech['bounds'].values()))['minZDuringSweep'])))
write(E/'cpu.json',dict(packageSha256sums=H,packageFiles=handoff['total'],identityVerified=True,fbx=rows,gears=gears,
    authorsChecksReferenced=dict(path=str(P/'reports/check.json'),sha256=sha(P/'reports/check.json'),total=44,rerun=False),
    notes=['Native import pending; no physical walkability or actual rover sweep claimed.',
           'closedBounds source check includes hull/glass/two cargo doors/upper stair only, not all stowed parts.',
           'Cargo checks are translated conservative box, crew check is 2D occupancy plus selected headroom samples.',
           'view-2-cutaway-access is visually blocked by hull; not useful evidence of internal access.'],
    authorImagesInspected=[dict(path=str(p),sha256=sha(p)) for p in sorted((P/'views').glob('*.png'))],
    gpuVerified=False,installed=False))
contract=dict(task='MAIN452',status='approved bounded mechanism prototype; not flight or player release',
    package=dict(path=str(P),sha256sums=H),supersedesNoFiles=True,
    output=dict(source='ART-SHIP-C03-playable-v1/source-p1-mechanisms',candidate='ART-SHIP-C03-playable-v1/candidate-p1-mechanisms'),
    major='Three landing-gear stowage and cargo lift transitions as one mechanical increment',
    preserve=['v2.1 silhouette and origin','deployed pad contact positions and pad diameters','deck Z -30 cm and cockpit Z 100 cm',
              'four bays, two cargo-door openings, fixed radiators, two embedded nozzles','P0 frozen source and package'],
    gear=dict(allowed=['split strut / telescoping section / swivel pad','necessary opening and simple doors only inside existing gear bays'],
        prohibited=['relocate contact points','raise cabin floor','grow hull or conceal clipping'],
        deployedContactsFrom='data/layout.json layout.gears',stowedFit='inside actual bay and beneath deck; no part outside belly',
        sampleRequired='continuous path interference and minimum Z, with resolution and limitations; endpoints alone insufficient',
        engineDecision='Retract only airborne; minimum clearance derived from the repaired sweep, not forced ground retraction'),
    lift=dict(issue='8 cm step both at deck and ground',roverWheelRadiusCm=8.5,source='WayfarerCargo.cpp RoverPose Distance/.085f',
        allowed=['stowable bridge or ramp ends'],maxRampDegrees=10,maxDiscontinuityCm=1,
        preservePlatformClearCm=[220,200],minHatchClearCm=220,realRoverSweepBy='Codex after native binding',
        noHullCutBelowSill=True,noTimingChange=True),
    interface=dict(units='UE centimetres, original ship origin',matrices='declare local-to-parent or ship-space explicitly',
        normalized='retain existing per-mechanism 0/1 direction; gear 0 deployed and 1 stowed',
        required=['parent','local pivot','axis','travel','endpoint/intermediate matrices','swept bounds','moving collision proposal']),
    cabin=dict(flightDeckZCm=100,stairs=7,status='accepted for greybox only; native ingress and view remain',
        robot='Service targets stay on main deck; no requirement for the wheeled engineer to climb cockpit stairs',
        boardingCollision='38 degree continuous ramp for initial native test; no current request for decorative steps/rails',
        lowHeadroom='179 cm instrument area is not a standing destination; preserve actual capsule clearance at seat ingress'),
    backup=dict(task='one effective cutaway plus seat ingress and low headroom evidence',
        replacesEvidence='views/view-2-cutaway-access.png is occluded by hull',
        show=['four bays','port transfer aisle','starboard service aisle','boarding entrance','cockpit stairs'],
        geometryChangesAllowed=False,existingMarkersReused=True,
        headroom='instrument-plane sample 179 cm is not approval for a standing/walking route; map standing zone and seated view'),
    limits=dict(totalTrianglesMax=25000,materialSlotsMax=6,newTextures=0,maxCpuImages=3,longVideo=False,
        attemptsMax=2,stop='If two substantive attempts cannot fit without protected changes, report exact deficit; continue independent backup.'),
    cleanup='Only own reproducible work outputs; preserve editable source, frozen packages, unique evidence, saves and Unity',
    installed=False,unrealVerified=False,gpuVerified=False)
write(LAB/'Docs/ArtContracts/ART-SHIP-C03-mechanisms-main452.json',contract)
prompt='''先读ArtRequests MAIN452和ART-SHIP-C03-mechanisms-main452.json。P0 285b7b65…冻结，已过完整性核对，可供隔离原生导入，不代表整船可用。
主要阶段：另开source-p1-mechanisms和candidate-p1-mechanisms，完成三架收纳与货梯接驳。起落架可拆支柱/伸缩段/转平接地盘，保持展开接地点、盘尺寸、原舱位、甲板和外形；原舱内可补必要开口与简单舱门。收起容于舱位，不穿甲板或露腹；给连续扫掠和最低点，收架离地时机由工程定。后货梯上下8cm台阶补可收纳坡边/搭板，目标≤10°、断差≤1cm，保留220×200净平台与≥220货门净高；现装车轮半径8.5cm，实际车扫掠由工程验，不以平移箱体冒称通过。父子件/局部轴心/单位/矩阵空间/行程/随动碰撞明确，未变件按路径SHA复用。
备用：P0剖视图仍被壳遮满，只补一张有效剖视，展示四货位、两通道、登船和驾驶甲板台阶，附座椅进出与仪表前低净高范围；复用21挂点，无证据不改座舱。全船≤25k三角/6槽，无新贴图、生活区精装、长片；最多3张CPU图，两次无解交差额，不扩轮廓。保留冻结包、源、唯一证据，清本轮可再生临时物；不写Unreal正式资产/存档/Unity。N374-01不在本轮。'''
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf-8'))
block='''## MAIN452 · 雪鸮灰模接收与机构收口（Codex，2026-11-11，进行中）

实际新增交付：MAIN451收尾时发现作者P0 285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6已交42文件，不再沿用“等灰模”。逐文件登记通过，原始16FBX合计9296三角/5槽/双UV与装配边界复核，三架端点矩阵独立作用于FBX顶点复算；作者44项按明确范围引用，不重复重建。四张CPU图已审，剖视图仍被船壳遮挡，不当内部通行证据。原生导入在独立资产宿主进行，不写正式Content。

工程决定已在聊天先给完整提示词并写ART-SHIP-C03-mechanisms-main452.json：主要阶段为三架转平接地盘/伸缩支柱收纳与货梯8cm接驳坡边；保留接地点/盘面/甲板/舱位/外形，只在原架舱内必要开口。现装搬运车轮半径8.5cm，不能以平移检查箱替代真实车。备用为有效剖视与驾驶座进出/低净高证据，未变件按SHA复用，无PBR或整船重出。两次无解报告具体缺口，不擅改轮廓。

已知边界：closedBounds实际只检查船壳/玻璃/两货门/登船上段，并非全部机构收纳；三架局部收纳冲突保留。胶囊为平面搜索加局部净高，不能称UE真实走通。正式桌面/编辑器448保持，个人档不访问，Unity/作者冻结包不动。CPU证据Vessel452/cpu.json，原生/工程回执随后补全。

'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN451 · 按船型装卸与搬运路径',block,identity='## MAIN452 · 雪鸮灰模接收与机构收口')
print(json.dumps(dict(package=H,files=handoff['total'],parts=len(rows),triangles=sum(x['triangles'] for x in rows.values()),contract='MAIN452',gears=gears),ensure_ascii=False))
