"""Bound the next author phase to reusable physical screen surfaces."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]; E=LAB/'Automation/Evidence/Vessel457'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import write,sha
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
def ref(p):return dict(path=str(p),sha256=sha(p))
prompt='''先读 ArtRequests MAIN457 与 ART-SHIP-C03-cockpit-surfaces-main457.json。滑架 r1 已通过隔离原生装卸验证，E456-01/02关闭，不重做滑架/八支承、不重出包。0.18cm顶板按工程灰模接受，最终观感和承载设定未验收。

主要阶段：给雪鸮现有三块仪表提供能直接安装现装Slate的2:1屏面与必要支架。instrument0飞行导航、instrument1船舶状态、instrument2货运，1024×512；不新画UI、不新增读数、文字、纹理。先检查P0已有平面72×40cm能否直接复用；屏有效区70×35cm。相机固定(842,0,220)cm、+X前/+Z上、水平FOV76°，16:9。主屏正前完整可见；两侧屏可水平转头±60°、俯视不超过15°查看，不改相机、座椅或玻璃。

仅允许原三块instrument_*_plane局部调整：各中心X892..912，Z182..200，Y分别相对原0/-85/+85平移不超过10cm；法向相对-X偏转不超过30°。必要支架在上述屏体至现装台面顶Z162之间，不侵入玩家通道或窗框。保留主台面、座椅、七级台阶、玻璃、其它内衬、碰撞与全船轮廓。若同件SM_C03_Interior必须重导，只改这三个原子块及相连支架，其它顶点/面按语义组比较不变。不得只让屏漂浮或关闭遮挡来通过。

交付surface-bindings.json：稳定id、源件/原组名、屏面中心/法向/上向/宽高、屏前偏移0.1cm、对应instrument0/1/2、被替换面；附驾驶座正视与侧视投影/几何遮挡结论。只有现件不够用才交局部FBX；新增总计≤600三角、沿用mat_0028/mat_0003、无碰撞/新贴图。屏前不新增不可见遮挡、穿插，三块原界面不烘焙进模型。

备用：在现有制冷柜A/B检修面内提供两块2:1设备屏安装矩形。用candidate-p2-lift-support-r1/data/robot-contact-sites.json避开接触点与既有伸臂包络；柜体和动作不改，不造新设备/界面。只交中心/法向/上向/尺寸/父件/空间检查，容量不足列出阻挡件，不猜内容与数据。

另目录source-p3-cockpit/candidate-p3-cockpit，一次完整增量；未改文件按路径与SHA引用，可编辑源、绑定/差分、最多2张CPU检视图，两次局部尝试无解即报告缺口。不做长片或重复出图。工程负责Slate接入、屏幕刷新、实际坐姿/转头、Shipping/GPU验收。冻结包、概念源、Unity、存档和正式工程不改；清理仅本轮可再生临时物。N374-01仍留实际UI11交付。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
write(LAB/'Docs/ArtContracts/ART-SHIP-C03-cockpit-surfaces-main457.json',dict(
 task='MAIN457',phase='C03 physical cockpit screen installation; existing UI reused',
 source=[ref(P/'staging-p0/SHA256SUMS.txt'),ref(P/'staging-p0/data/markers.json'),ref(P/'source-p0/c3_layout.py'),ref(P/'candidate-p2-lift-support-r1/SHA256SUMS.txt'),ref(P/'candidate-p2-lift-support-r1/data/robot-contact-sites.json'),ref(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCabinPresentation.cpp')],
 camera=dict(positionCm=[842,0,220],forward=[1,0,0],up=[0,0,1],horizontalFov=76,aspect='16:9',fixed=True),
 screens=[dict(id='instrument'+str(i),authorMarker='instrument_'+str(i),initialCenterCm=[902,y,182],centerMinCm=[892,y-10,182],centerMaxCm=[912,y+10,200],validSizeCm=[70,35],normal=[-1,0,0],up=[0,0,1],normalDeviationMaxDegrees=30,drawSize=[1024,512],frontOffsetCm=.1) for i,y in enumerate([0,-85,85])],
 visibility=dict(primary='Full active rectangle in forward view, no camera change',secondary='Full active rectangle with yaw within +/-60 and downward pitch at most15; no camera translation',occlusion='Retain existing glass, hull, console, seat and other parts during visibility checks; report baseline window silhouette and any new obstruction'),
 geometry=dict(allowed='three instrument_*_plane groups and minimum connected supports down to console top Z162',preserve='all other semantic groups and ship silhouette, original collision, seat/camera, steps, existing console',addedTrianglesMax=600,slots=['mat_0028','mat_0003'],newTextures=0,newCollision=False),
 backup=dict(goal='Two existing cooling service-screen rectangles',source=ref(P/'candidate-p2-lift-support-r1/data/robot-contact-sites.json'),preserve='cabinet geometry, robot contact points and motion',output='2:1 surface rectangles within existing service panels, excluding tool-contact/work envelope; exact obstruction if unavailable'),
 delivery=dict(directory='candidate-p3-cockpit',source='source-p3-cockpit',files=['surface-bindings.json','replacement/reuse SHA map','local FBX only if needed','editable source','projection/occlusion evidence'],imagesMax=2,attemptsMax=2),
 noNewGameplay=True,authorFlags=dict(installed=False,unrealVerified=False,gpuVerified=False),prompt=ref(E/'claude-prompt.txt')))
print('MAIN457 cockpit contract and prompt written')
