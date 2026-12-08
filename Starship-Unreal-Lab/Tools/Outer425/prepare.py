"""MAIN425 bounded world expansion handoff; no author assets are modified."""
import json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Outer425'
OUT.mkdir(parents=True,exist_ok=True)
sites=[
 dict(id='outer_hub',name='北辰补给站',stellarMetres=[80e9,4e9,32e9],up=[0,1,0],legacyMetres=[-9000,2000,5000],role='靠泊、交易补给、矿带合同',triangles=20000),
 dict(id='belt_mine',name='砾环采掘点',stellarMetres=[80.22e9,4.12e9,32.18e9],up=[.25,.96,-.1],legacyMetres=[9000,-1600,6000],role='采掘设备补给、封装矿料外运；不开放普通市场',triangles=15000),
 dict(id='silent_relay',name='寂静中继站',stellarMetres=[79.84e9,3.85e9,32.31e9],up=[-.2,.97,.1],legacyMetres=[6000,3000,9000],role='废弃中继设备回收；不开放普通市场或港修',triangles=12000)]
contract=dict(task='MAIN425',id='ART-WORLD-04-outer-belt-p0',status='authorized-greybox',sites=sites,
 coordinates=dict(stellar='double metres, simulation Y-up; existing five locations unchanged',local='UE centimetres, +X ship-forward, +Y right, +Z up; origin at docked ship origin'),
 keepClearCm=dict(approach=dict(min=[-50000,-4500,-500],max=[50000,4500,3500]),pad=dict(min=[-7000,-6000,-185],max=[7000,6000,3500])),
 floor=dict(topCm=-165,engineeringAdjustsToHull=True,collisionOwner='Codex',authorCollision=False),
 main='三个地点灰盒及矿带三维布局，一次交完整阶段；旧五港、船体、门梯、装卸与存档不动',
 backup='同包航标与模块复用索引；每港三个进近门左右航标，不另造图集或文字说明页',
 delivery=['README.md','source editable scene/scripts','fbx modular centimetre pieces','assembly.json with local transforms','markers.json','reuse.json with path and SHA','manifest.json','SHA256SUMS.txt'],
 limits=dict(materialSlots=3,newTextures=0,previewFramesTotal=6,continuousVideo=False,lodRequired=False),
 acceptance=['原点/轴系/单位正确，分件装配可重建','不侵入保护体；平台不擅改碰撞','三个地点在通常整船视距有不同轮廓：补给站、岩体采掘设施、受损中继','全部证据明确CPU或原生；不声称游戏验收'],
 stop=['须改旧港或船体/玩法时先列缺口','最多两次低成本灰盒尝试；不渲连续长片','未知工程接口留空，不捏造读数'],
 installed=False,unrealVerified=False,gpuVerified=False)
(LAB/'Docs/ArtContracts/ART-WORLD-04-outer-belt-main425.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n','utf-8')
prompt='''请先读 ArtRequests MAIN425、《玩家界面文案必读》与 ART-WORLD-04-outer-belt-main425.json。
主任务改为外缘矿带完整灰盒阶段：北辰补给站、砾环采掘点、寂静中继站。坐标、停靠原点和保护体以契约为准。先交三个地点的空间关系和分件灰盒，让玩家能区分落脚补给、生产采掘、废弃回收；复用已有站点/矿业模块，只读引用路径与 SHA。核心区五港、K-01、内饰、门梯、碰撞和存档不改。
北辰预算20k、砾环15k、寂静12k三角，各不超过3个共享灰材质槽；本阶段不做PBR/新纹理/精细LOD或长片。三港合计最多6张低成本CPU关键帧，单位cm、局部+X前+Y右+Z上。泊位平台及起降碰撞由Codex负责；保护体内不得放设施，三个港都先用外部泊位。
备用项：同包整理三个进近门的左右航标位置与现有模块复用索引（路径、SHA、用途、装配轴心），不另出冗余样板。主任务完成后做备用，再统一交付。
交 ART-WORLD-04-outer-belt-v1/staging-p0；包含可编辑源、分件FBX、装配、挂点、复用表、清单与SHA。验收边界、停止条件见契约；未知工程参数不猜。现有MAIN423船体细化保留成果，本轮不继续无关精修。所有冻结包只读，后台低CPU预算；清理仅本任务可再生工作目录，保留源与证据。不要直接覆盖Unreal或重建游戏。
'''
(OUT/'claude-prompt.txt').write_text(prompt,'utf-8')
entry='''## MAIN425 · 外缘矿带首个可玩阶段开工（Codex，2026-11-10）

用户确认扩大宇宙。本轮新增北辰补给站、砾环采掘点、寂静中继站，复用双精度星系、量子、靠泊和装卸；接入补给、矿料运输与中继设备回收。旧五港及已签合同不改；普通量子15–25秒、长线沿用现有上限。先工程灰盒，不等待精模；保存事务与旧档兼容用独立档验证。

**给Claude（已先在聊天告知）**：完整主要任务为三地点灰盒与三维布局；备用为同包进近航标与模块复用索引。契约 `Docs/ArtContracts/ART-WORLD-04-outer-belt-main425.json`，完整提示词 `Automation/Evidence/Outer425/claude-prompt.txt`。MAIN423已有细化保留，不销毁或重复出包；本轮优先新区域，不开新船、武器树或基地系统。作者只交资源，不改正式工程。

状态：工程实施中；尚未编译、实拍或发布。桌面/编辑器保持MAIN424。首检无玩家游戏，GPU约10.6%；实拍仍须临时持续20秒门禁。保留个人档、Unity及冻结包。

'''
for p in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
 old=p.read_text('utf-8-sig')
 if not old.startswith('## MAIN425'):p.write_text(entry+old,'utf-8')
print('MAIN425 contract and Claude prompt written.')
