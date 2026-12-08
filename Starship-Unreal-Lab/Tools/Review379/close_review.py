"""Record the manually reviewed native visibility evidence and scoped author contract."""
import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from review import LAB,PKG,OUT,EXPECTED,sha,read
import capture
resource=read(OUT/'resource-review.json');assert resource['passed']
images=[];rows=[];binary=read(capture.core.OUT/'shipping/build.json')
for height in (720,1080):
 d=capture.core.OUT/f'shipping/{height}';assert capture.core.accepted(d,binary['sha'],height)
 r=read(d/'phase-108.json')['presentationMetrics'];assert r['passed']
 c=next(x for x in r['components'] if x['id']=='02460')
 assert c['visible'] and not c['actorHidden'] and c['asset']=='/Game/Wayfarer/Meshes/batch_013_part_02460.batch_013_part_02460'
 for n,h in read(d/'originals.json').items():images.append(dict(height=height,path=str(d/n),sha256=h))
 a=np.asarray(Image.open(d/'baseline.png').convert('RGB'),dtype=float)
 b=np.asarray(Image.open(d/'hide-02460.png').convert('RGB'),dtype=float)
 c0=np.asarray(Image.open(d/'restored.png').convert('RGB'),dtype=float)
 # Upper viewport only: excludes HUD and naturally expiring notification.
 y0,y1=int(height*.18),int(height*.64);w=a.shape[1]
 delta=np.abs(a-b).max(2);restore=np.abs(a-c0).max(2)
 rois={'left':(0,int(w*.23)),'right':(int(w*.77),w)}
 stats={k:dict(changedAbove30=int((delta[y0:y1,l:r]>30).sum()),restoredAbove30=int((restore[y0:y1,l:r]>30).sum())) for k,(l,r) in rois.items()}
 assert all(x['changedAbove30']>100 and x['restoredAbove30']<x['changedAbove30']*.1 for x in stats.values())
 rows.append(dict(height=height,component=c,regionStats=stats))
assert sha(PKG/'SHA256SUMS.txt')==EXPECTED
assert all(sha(PKG/n)==h for n,h in resource['contentHashes'].items())
assert all(sha(Path(r['path']))==r['sha256'] for r in resource['nativeAssets'])
review=dict(task='MAIN379',status='proposal-accepted-candidate-authorized',package=str(PKG),packageSha256=EXPECTED,
 conclusions={
 'scope':'仅part_01838中左70–71、右68–69四个源三角形；其余102面、主框、密封条、玻璃、part_02460均不动。面序号同时用resource-review顶点位置确认。',
 'rim':'两档真实Shipping逐件显隐确认亮边由batch_013_part_02460 / Cockpit_n01815贡献。隐藏01838后仍在，隐藏02460后消失，恢复回来。此结论是组件归属，不是删除该组件的许可。',
 'width':'接受驾驶座UE(725,0,187)、旋转0、水平FOV76、720p/1080p屏宽不超过基线。作者3点栅格值与工程解析值口径不同；工程每侧每档1001有限样本宽度均缩小，一侧轮廓最大外移0.8374px。候选须另验完整可见柱长、转头、玻璃间隙、上下接头及外视；不能以数学投影当实机通过。',
 'importer':'Codex负责原生导入、隔离验收和最终定向替换。Claude只另目录交候选，不直接覆盖工程。'},
 candidate=dict(directory=str(PKG.parent/'candidate-p1'),section='C',backWidthCm=3.7,depthTowardPilotCm=1.,bevelCm=.5,glassGapCm=.4,
  expectedTriangles=142,maxTriangles=150,closedNewStrutsOnly=True,unchangedOtherTriangles=102,materialSlot='mat_0202',collision='NoCollision',castShadow=True,
  preserve=['原点/单位/轴向/变换','现有其余顶点、三角拓扑、UV、法线和材质槽','所有其它模型、碰撞、机构和灯光'],
  required=['完整替换件FBX、可编辑源、清单SHA','四面删除/新面新增映射和其余102面一致性','仅新增柱封闭、朝外、无退化/穿插/闪烁','最多四张同机位静态对照，不渲长片','GPU/installed等标记false，工程验收另记']),
 nativeAssets=resource['nativeAssets'],nativeVisibility=dict(testOnly=True,binarySha256=binary['sha'],executor='Review374 fixed guard reused; its legacy task label is MAIN374; actual probe/outputs belong to Review379',
  scope='当前源码+已发布372几何cook；固定驾驶座相机，启明机库背景。非飞行轨迹/人工游玩，不是候选模型验收。',images=images,measurements=rows,
  invariants='每次仅一个组件可见性变化并恢复；其它材质/碰撞/阴影与会话数据不变。事务前后变换不变，跨帧允许原机构自然运动。',
  osWindows=0,osInput=False,uac=False,personalSaveAccess=False),
 authorBlockingRepairs=[],productionGeometryChanged=False,installed=False,desktopVersion=378,
 next='NEED-06实体货签testOnly接入与F12双档实拍。N374-01并入下次实际UI交付；无证实缺陷不改图集。')
(OUT/'visibility-review.json').write_text(json.dumps(review['nativeVisibility'],ensure_ascii=False,indent=2),'utf8')
(OUT/'originals-for-claude.json').write_text(json.dumps(dict(task='MAIN379',purpose='亮边归属诊断，非候选验收',images=images),ensure_ascii=False,indent=2),'utf8')
dest=LAB/'Docs/ArtContracts/ART-OPT-02-struts-main379-review.json';dest.write_text(json.dumps(review,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(passed=True,rim='part_02460',shots=len(images),receipt=str(dest),target=resource['nativeAssets'][0]),ensure_ascii=False))
