"""Record the announced, bounded author stage; never alter frozen packages."""
import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]
A=L.parent/'Starship-Interior'
P=A/'artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
E=L/'Automation/Evidence/Cabin523'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def write(p,d):p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
B=L/'Content/Vessels/C03/bindings.json';b=json.loads(B.read_bytes())
private=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sources=[B,L/'Config/DefaultGame.ini',*[private/n for n in ('WayfarerVesselInterior.cpp','WayfarerLighting.cpp','WayfarerEngineerPawn.cpp','WayfarerRobotVisual.cpp','WayfarerEngineer.cpp','WayfarerBenchMotion.cpp','WayfarerBenchKeys.inl','WayfarerVesselBinding.cpp')],
 P/'candidate-p22-cockpit-surfaces/fbx/SM_C03_Interior.fbx',P/'candidate-p24-cockpit-joints/fbx/SM_C03_CockpitClosure.fbx',P/'candidate-p8-interior-material/fbx/SM_C03_Deck.fbx',P/'candidate-p21-deck-zoning/data/bindings.json',P/'staging-p0/fbx/SM_C03_Glass.fbx',P/'candidate-p12-cabin-fixtures/data/instances.json',P/'candidate-p24-cockpit-joints/backup/engineering-contact-map.json']
ct=dict(task='MAIN523',candidateOnly=True,author='Claude',goal='走近可辨驾驶台漆面、座椅、支架；坐姿屏幕/窗景清楚；楼梯回看无扩大亮斑或大片死黑。',
 main=dict(outputDirectory=str(P/'candidate-p25-cockpit-lighting'),sourceDirectory=str(P/'source-p25-cockpit-lighting'),
  editableLights=['cockpit_ambient','helm_stair'],additionalLightsMaximum=1,newLightId='cockpit_task',
  placementRegionShipCm={'x':[500,940],'y':[-280,280],'z':[100,360]},
  placementRule='范围盒不是净空许可；只可放当前实际安装面与舱内空气体积，避开玻璃、屏幕/支架、座位进出和楼梯。移动灯时必须同步灯具，不得悬空补光。',
  reusableFixtures=['/Game/Wayfarer/Inspection482/Fixtures/SM_C03_Fixture_Panel','/Game/Wayfarer/Inspection482/Fixtures/SM_C03_Fixture_Task'],
  reusableMaterials=['/Game/Wayfarer/Materials/Instances/MI_mat_0000','/Game/Wayfarer/Inspection482/Fixtures/M_C03_FixtureLens'],
  newGeometry=0,newTextures=0,newMaterials=0,
  unchanged=['曝光/局部曝光/色调映射','材质、屏幕、玻璃','其它十灯','轮廓、碰撞、机构、存档和玩法'],
  minimumDelivery=['一套lighting-layout.json、原值/候选值/回退','安装面、光路/遮挡说明及灯壳矩阵','三机位视线与通行保护；最多3张640定位图，不做长片'],
  stops=['MAIN520/521原位加亮和原位向下聚光停止，不重复。','只交一套布局，最多一次有几何依据的定向修正。','不能解释相对两个失败实验的改变依据则只交分析，停止渲染。','工程1080筛选无正常视距收益就停，不补720、不安装；更亮不等于改善。']),
 perLightFields=dict(installed=['id','position','direction','preset','type','sourceIntensity','rangeCm','coneDegrees','color','fixture'],
  engineeringPlanned={'sourceRadiusCm':'0..12 cm','softSourceRadiusCm':'0..24 cm','innerConeDegrees':'spot半角0..78','outerConeDegrees':'spot半角inner..89'},
  note='每灯字段尚未接线；默认保持现装Profile。作者给显式建议值和理由，不修改工程全局设置、不假称已支持。只用point/spot。'),
 backup=dict(output='backup/pump-work-entry-map.json',station=b['services']['pump'],
  scope='只读核C03冷链泵组：诊断/隔离/更换/复测时的到岗、等待、授权、工作和玩家接管/撤回；对现装移动、BenchMotion、工具尖端与Cooling_B接触面。',
  delivery=['状态—实际动作入口与源码行/SHA；已有/仅移动待机/缺接口分开','确有缺口时仅交复用现有动作的最小接口与接触映射，标静态推算限制'],
  prohibited=['不制作新动画/骨骼','不改工单/时长/玩法','不重交engineering映射','不出新图或另一个包']),
 sources=[ref(p) for p in sources],baselineLights=[r for r in b['scene']['lights'] if r['id'] in ('cockpit_ambient','helm_stair')],
 evidence=[ref(E/'light-clearance.json'),ref(L/'Automation/Evidence/Joints522/originals-for-claude.json'),*[ref(L/f'Automation/Evidence/Cabin{n}/review-rejected.json') for n in (520,521)],*[ref(L/f'Automation/Evidence/Cabin{n}/terminal/shipping/1080/originals.json') for n in (520,521)]],
 limits=['12cm光源半径大于6/4cm顶棚间隙只是几何不匹配，未证明是亮斑唯一成因。','MAIN520/521为旧P23实拍；新P24原图为Joints522，不能混称。','CPU图不证明真实亮度，工程接线后普通客户端验收。'],
 authorFlags={'installed':False,'unrealVerified':False,'gpuVerified':False})
write(L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-lighting-main523.json',ct)
block='''## MAIN523 · 驾驶区完整配光布局与泵组动作映射（Codex，2026-11-14）

已先在聊天给Claude完整提示词。P24已安装MAIN522，无作者返修/重包；桌面cdadba09…，原图Joints522。长期阶段一仍未完成，右前小缺口及照明明确保留。

新依据：实际不透明FBX双面轴向射线，cockpit_ambient距顶棚6.001cm、helm_stair为3.998cm，现装SourceRadius为12cm。只说明尺度不匹配，不当亮斑唯一根因。MAIN520/521两次原位置参数实验停止；本项改为实际安装面、灯具位置及光路完整布局，不重复单灯加亮。

Claude主项：按ART-SHIP-C03-cockpit-lighting-main523.json，另目录candidate-p25-cockpit-lighting，调整两盏驾驶区灯及最多一盏有实体灯具的工作灯；复用P12，无新网格/贴图，不改曝光、材质、屏幕、其它十灯或通行。只交一套布局及最多三张640定位图，最多一次几何定向修正；不能解释两次失败则停止渲染。每灯半径/锥角为工程待接字段，不假称现装支持。

独立备用：C03冷链泵组机器人状态—动作入口只读映射，核真实维修是否已有伸臂驱动，缺口只列复用接口，不制作新动画、不重交engineering表。工程继续真实C03接触与光路诊断；作者源/候选由Claude单写。不重做红隼货箱已停止的参数实验。
'''
for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
 md.insert_before(p,'## MAIN522 · P24前舱接缝已安装',block,identity='## MAIN523 · 驾驶区完整配光布局与泵组动作映射')
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf-8');a=s.index('下一动作：P24已完成');z=s.index('\r\n\r\nMAIN517：',a)
s=s[:a]+'下一动作：P24已安装桌面MAIN522，不继续第三次接缝微调。依据两灯距顶棚6/4cm而光源半径12cm的CPU测量，Claude按MAIN523做一套完整安装面/配光候选，允许移动两灯和最多一盏有实体灯具工作灯；不重复MAIN520/521失败参数。备用只读核C03冷链泵组机器人动作入口。工程保留原光照直到新候选普通实拍有收益；长期目标仍活动。'+s[z:]
md.atomic_write(p,md.crlf(s),expected=raw)
print('MAIN523 recorded; desktop MAIN522 unchanged.')
