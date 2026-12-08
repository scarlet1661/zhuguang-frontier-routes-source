"""Record the user-approved three-part art scope; no game or author-asset writes."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;OUT=LAB/'Automation/Evidence/Exterior407'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
old=LAB/'Automation/Evidence/Exterior406/source-index.json';index=json.loads(old.read_bytes())
parts=[p for p in index['parts'] if p['id'] in ['part_02484','part_02487','part_02478']]
assert len(parts)==3 and sum(p['triangles'] for p in parts)==10129
for p in parts:
 for field in ['sourceFbx','rawMesh','nativeAsset']:
  assert sha(ROOT/p[field]['path'])==p[field]['sha256']
contract={
 'task':'MAIN407','artId':'ART-K01-01-port-section','status':'author_production_ready',
 'decision':'用户明确批准新的左舷完整样段。MAIN406视觉未通过且保持关闭；本轮不是原12件继续无边界微调。',
 'baselineVersion':405,'sourceIndex':{'path':str(old.relative_to(ROOT)),'sha256':sha(old)},'parts':parts,
 'output':'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0',
 'editableSource':'另建 source-port-section / work-port-section；可以读取已有源与候选，不写冻结目录。',
 'scope':{
  'mainHull':'part_02484 是全船件。只修改UE负Y左舷外表面及其局部连接。跨中心线、右舷、内部表面与未选区域保留；作者记录改动面集合。不得按局部FBX坐标Y直接分侧。',
  'shoulder':'part_02487 左舷动力肩，允许原外包络内局部面片/截面/法线重做，接合边界与机构净空不动。',
  'cowl':'part_02478 左舷发动机罩，允许局部内收细化；尾封口、喷口、破口甲块、其它部件不动。',
  'geometry':'保持整体轮廓、主要硬转折、尺寸、原点、装配、开口和连接边界；允许局部重新拓扑以建立真实厚度/接合及消除无意分面高光。AABB内不等于空闲，禁止向舱内/机构空间挤入。',
  'materials':'涂装壳板、承接结构、少量裸金属分职责；不是整块涂漆面都设为金属。只用三件私有实例，槽名/顺序/数量不变。未选区域外观不变。',
  'avoid':'不靠加粗黑缝、随机刻线/螺丝、污渍、曝光变化凑改善，不重做全船轮廓。'},
 'budget':{'sourceTrianglesWholeThreeParts':10129,'candidateTrianglesWholeThreePartsMax':16000,
  'textureSetMax':'一套共享≤2048 BaseColor(sRGB)/ORM(linear)；必要才加DirectX法线，不要求无作用平坦法线图。优先复用原图集。',
  'threadsMax':4,'cpuCapPercent':20,'concurrentBlenderJobs':1,'gpu':False,'longVideo':False,'renderEstimateStopMinutes':15},
 'deliver':[
  '三个实际改动FBX与可编辑源；未改源/材质按路径SHA复用。',
  '改动面范围、接合边界、原点/槽位/绕序/法线/UV与包络检查；替换和回退清单。',
  '一组全船正常斜侧前后对照，机位/曝光/光照相同且全船入画；一张仅说明接合结构的局部图可选。CPU图如实标注。',
  '工作重点是三个部位连续的材料和装配关系；正常游玩视距收益不足就明确具体边界，不自动扩大或反复重渲。'],
 'backup':{'start':'完成样段几何后可独立做，不等GPU','task':'本样段UV接缝、显式硬边/法线与材料分区收口，加上三件定向导出和回退映射。属于同一交付，不另做小包或扩右舷。'},
 'engineering':{'lighting':'检查现装原生灯光/反射/曝光；隔离1080p原状/天光减半/Lumen反射关闭各一图，诊断不代表画面优化已通过。',
  'candidate':'交齐后只做必要原生检查，同机位720p/1080p前后各一图及一次视角移动。外观确有改善、无轮廓/接缝/内饰/碰撞退化才安装并更新桌面。',
  'reuse':'不重测已通过货运/维修/自卫或12件旧候选，不重导未变化资源。'},
 'preserve':['内饰/玻璃/窗柱/驾驶视野','碰撞/门梯/起落架/货梯/机构动画','炮塔/喷口/尾焰/破口挂点','个人存档/Unity备用/所有作者冻结包'],
 'installed':False,'unrealVerified':False,'gpuVerified':False}
cp=LAB/'Docs/ArtContracts/ART-K01-01-port-section-main407.json';assert not cp.exists();write(cp,contract)
prompt='''先读 ArtRequests MAIN407、ART-K01-01-port-section-main407.json 和美术资源与优化清单。用户已批准新的左舷完整样段，MAIN406未通过候选不安装、不重包。
主任务：另建 source-port-section / work-port-section，最终交 candidate-port-section-p0。只做 part_02484 主船壳左舷外表面、part_02487 动力肩、part_02478 发动机罩，三件连贯设计。原源FBX、现装uasset与SHA均在契约 parts；主船壳整件跨两侧，先按UE坐标核对左舷负Y，只改该侧及局部连接，未选区域不变。
保留整船轮廓、主要硬转折、比例、原点、接合边界、内饰、碰撞和机构空间；允许在原外包络内重做局部面片、截面与法线。把涂装壳板、承接结构、动力罩的厚度与装配关系做实，消除无意的分面高光。材料职责明确：涂漆壳板、暗色结构、少量裸金属；不靠加粗黑缝、随机螺丝、污渍或提高曝光。
沿用槽名与顺序，三件私有材质，不改共享MI；整组三个完整网格≤16000三角，一套共享≤2K贴图，必要才加DirectX法线。原包只读，未改项路径SHA复用。当前工程正检查灯光和反射，先做结构与材料分区，不为迁就当前亮度反复改色。
交可编辑源、三个替换件、材料、改动面与保护边界、替换/回退清单，以及一组整船正常斜侧同机位同曝光对照。局部结构说明最多加一图。使用现有检查器，不新建测试体系、长片或多轮无收益试稿；渲染单任务≤4线程、总CPU上限20%，估时超过15分钟就降样本。
备用：样段几何完成后，直接收口本样段UV接缝、硬边/法线和三件导出映射，不等GPU，不扩到另一侧或其它零件、不另出小包。正常视距改善已成立就交；受边界限制无收益，指出具体部件/限制后停，不私自扩范围。
工程收到后隔离实拍。确有改善才正式接入并更新桌面；不要覆盖Unreal、Unity、存档或冻结包。
'''
OUT.mkdir(parents=True,exist_ok=True);(OUT/'claude-prompt.txt').write_text(prompt,'utf-8')
section='''## MAIN407 · 左舷完整结构样段与光照/反射诊断（Codex，2026-11-08）

用户批准新的完整样段：主船壳part_02484只改左舷外表面、动力肩part_02487、发动机罩part_02478。允许原外包络内局部面片/截面/法线重做，整体轮廓、接合边界、内饰、碰撞及机构空间保持。MAIN406拒收结论和两个冻结包不改；不是原12件无边界第三轮微调。

**给Claude，现已可开工**：[新契约](ArtContracts/ART-K01-01-port-section-main407.json)、[完整提示词](../Automation/Evidence/Exterior407/claude-prompt.txt)。主项做三个部位连续的材料/实体接合；备用收口同样段UV、硬边/法线、导出和回退映射，不扩另一侧。原三件10129三角、候选整组三件≤16000，私有材质和共享≤2K图，沿原资源预算。新目录candidate-port-section-p0，旧源/冻结包只读。

工程并行检查当前实际灯光、反射与材质参数。初查无用户游戏、GPU约1%；拟复用普通权限隔离Shipping工具，在持续20秒空闲后只拍1080p原状/天光减半/关闭Lumen反射三图，其他参数同一；只作诊断，不当改善或发布证明。无需重跑旧玩法。新样段到齐后两档同机位正常视距对照，确有改善才正式安装更新桌面；目前桌面/编辑器仍MAIN405。

'''
p=LAB/'Docs/ArtRequests.md';s=p.read_text(encoding='utf-8-sig');i=s.find('## MAIN406');assert i>=0;s=s[:i]+section+s[i:];p.write_text(s,'utf-8')
p=LAB/'Docs/美术资源与优化清单.md';s=p.read_text(encoding='utf-8-sig');i=s.index('**当前优先级覆盖');s=s[:i]+'**当前任务 MAIN407**：用户批准左舷主船壳/动力肩/发动机罩完整样段，另目录局部结构与材料重做；工程先诊断现装光照反射。以[MAIN407契约](ArtContracts/ART-K01-01-port-section-main407.json)为准，不延长已拒收MAIN406的旧迭代，不扩整船轮廓。\n\n'+s[i:];p.write_text(s,'utf-8')
p=ROOT/'Starship-Interior/docs/并行开发.md';s=p.read_text(encoding='utf-8-sig');p.write_text(section.replace('(ArtContracts/','(../../Starship-Unreal-Lab/Docs/ArtContracts/').replace('(../Automation/','(../../Starship-Unreal-Lab/Automation/')+s,'utf-8')
sys.path.insert(0,str(LAB/'Tools'));from Workflow import plan
paths=['Tools/Exterior407/lighting.py','Tools/Exterior407/lighting.inl','Tools/Exterior407/prepare.py','Docs/ArtContracts/ART-K01-01-port-section-main407.json']
p=plan.create(paths,task='MAIN407',test_only=True,scope_review='只编译隔离诊断include；当前生产内容/配置不改；单机位三图测天光和反射贡献，非候选发布。')
p['diagnosticCapture']={'resolution':[1920,1080],'frames':['baseline','ambient-half','lumen-reflections-off'],'maxImages':3,'sameCameraExposure':True,'noGameplayRegression':True}
write(OUT/'plan.json',p);print('MAIN407 ready; three source identities verified; production unchanged')
