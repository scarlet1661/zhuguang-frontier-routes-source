import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel456';ROOT=LAB.parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support'
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
def ref(p):return dict(path=str(p),sha256=sha(p))
prompt='''先读 MAIN456 回执、ART-SHIP-C03-lift-support-repair-main456.json 和《美术资源与优化清单》。candidate-p2-lift-support（60bc8fbc…）保持冻结。8件原生导入、双UV、材质与原生Transform父子组合通过，不重做这些件，不重渲整船。

主要任务：只修货梯滑架的机构容纳空间。另建source-p2-lift-support-r1 / candidate-p2-lift-support-r1，只重交SM_C03_CargoLift_Carriage.fbx。将左右实心边梁改为能容纳现有支承、允许其向下展开的开口结构；底部和必要的内侧开口必须真实建出，保留合理壁厚，不能靠隐藏面或关闭碰撞掩盖。
同时处理滑架外移擦过门槛：只允许把两根边梁底部从Z -30向内收至Z -28.5cm或更高，顶面Z -22不变。工程在101个外移位置用原始FBX独立复算，此局部收底提案对船壳、内衬交叠0。桥板、平台、三坡边、门洞、船壳、内衬、轴心及260/230cm行程不改；开口与连接无法同时成立则报告缺口，不扩大范围。
两侧原边梁：X -886…-871、-649…-634，Y -440…-240cm。保留原外包络，内部按全部支承运动让位，不只挖静止姿态。非连接处目标净隙至少0.1cm；已有连接片/滑块0.05cm缝作为视觉装配容差接受；铰点配对误差≤0.01cm。仅列明的真实固定连接/销轴配合可相交。
8支承件、运动公式、材质按路径/SHA复用。滑架替换件≤600三角、原槽、0新贴图；交可编辑源、替换/复用表、局部扫掠，≤2张低成本剖视。细杆保留工程灰模，不因加粗另改机构；最终观感待整船实拍，不声称真实承载验证。

备用：两组制冷柜的机器人接触位准备。只读现装WayfarerBenchKeys.inl、WayfarerRobotVisual.cpp和冻结机器人源，复用现有伸臂动作。以雪鸮repair_cooling_a/b及cooling-service.json为范围，各站位只允许在主甲板平移±40cm并调整朝向；不改柜体/骨架/动作。交两站位、柜面接触点/法向，以及原动作完整包络是否碰柜体/货位的说明。不能复用则指出缺口，不自制新动作/界面。
CPU，每项最多2次有效尝试；未改件SHA引用，保留冻结包/概念源/Unity/存档，清重复临时物。工程负责新滑架原生复验、装卸联动和最终实拍。N374-01留实际UI11。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
write(LAB/'Docs/ArtContracts/ART-SHIP-C03-lift-support-repair-main456.json',dict(task='MAIN456',
 package=ref(P/'SHA256SUMS.txt'),delivery='candidate-p2-lift-support-r1',source='source-p2-lift-support-r1',
 blockers=[dict(id='E456-01',file='SM_C03_CargoLift_Carriage.fbx',problem='Closed solid beams pierced by deployment; four support pieces reproduced at t=.75.',target='Real bottom/inboard opening around support sweep; no hidden-face or collision workaround'),
 dict(id='E456-02',file='SM_C03_CargoLift_Carriage.fbx',problem='Frozen beams intersect aft sill hull strip and interior liner during extension.',target='Inward trim of beam underside to Z>=-28.5cm; retain top -22cm, bridge and all mechanism transforms')],
 envelope=dict(leftX=[-886,-871],rightX=[-649,-634],Y=[-440,-240],oldZ=[-30,-22],newBottomMin=-28.5),
 preserve=['bridge plate','platform','three ramps','hatch','hull','liner','pivots','260cm slide / 230cm lowering','eight support meshes and formulas'],
 tolerancesCm=dict(nonJointClearance=.1,existingVisualConnection=.05,jointMismatch=.01),
 budget=dict(replacementMeshes=1,trianglesMax=600,newTextures=0,slots='reuse original carriage slot(s)',imagesMax=2,attemptsPerTask=2),
 native=ref(E/'support-native/transform-r1/transforms.json'),geometry=ref(E/'support-native/geometry-review.json'),clearance=ref(E/'support-clearance.json'),
 backup=dict(goal='Two C03 cooling-cabinet contact placements for the existing work action, no new animation',
 sources=[ref(SRC/'Private/WayfarerBenchKeys.inl'),ref(SRC/'Private/WayfarerRobotVisual.cpp'),ref(P.parent/'staging-p0/data/cooling-service.json'),ref(P.parent/'staging-p0/data/markers.json')],
 bounds='Within 40cm in X/Y of repair_cooling_a/b on main deck, yaw free; cabinetry and robot motion unchanged',
 output=['two robot base placements','two tool contact points and outward normals','full existing work-motion clearance or exact incompatibility'],
 stop='No reusable pose after two attempts: report incompatibility; do not manufacture new animation or interfaces'),
 remaining=['real integrated scene binding/collision after beam repair','Shipping/GPU appearance and final install'],
 authorFlags=dict(installed=False,unrealVerified=False,gpuVerified=False),prompt=ref(E/'claude-prompt.txt')))
print('author scope written')
