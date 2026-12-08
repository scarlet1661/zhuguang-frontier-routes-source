"""Fix the next author's scope from existing native assets and normal-distance evidence."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]; ART=LAB.parent/'Starship-Interior'
OUT=LAB/'Automation/Evidence/Review382';OUT.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p.resolve()),'sha256':sha(p)}
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
manifest=LAB/'SourceData/RuntimeCargo/import-manifest.json';d=json.loads(manifest.read_bytes())
main_ids={'cpart_'+str(i).zfill(5) for i in (455,456,457,463,464,465)}
spare_ids={'cpart_'+str(i).zfill(5) for i in range(470,476)}
def parts(ids):
 rows=[]
 for p in d['parts']:
  if p['id'] not in ids:continue
  asset=LAB/'Content/Wayfarer/Runtime/Cargo/Meshes'/(Path(p['fbx']).stem+'_'+p['id']+'.uasset')
  rows.append(dict(p,source=ref(LAB/'SourceData/RuntimeCargo/FBX'/p['fbx']),native=ref(asset)))
 assert len(rows)==len(ids)
 return rows
images=[ref(LAB/f'Automation/Evidence/Review380/shipping-mips/{h}/{name}.png') for h in (720,1080) for name in ('ore-parts-F12','water-food-F12')]
contract={
 'task':'MAIN382','authorTask':'ART-OPT-01 cargo surface stage','candidateOnly':True,
 'priority':['已通过窗柱/货签无返修，不重包','完整主阶段：1U通用货箱箱壳与金属护边','独立备用：同箱型六段固定绑带'],
 'evidence':images,'evidenceScope':'Review380隔离Shipping正常F12货舱视距，不能称MAIN382正式客户端；本轮待发布。',
 'sourceManifest':ref(manifest),
 'primary':{
   'id':'OPT-01-CARGO','goal':'维持现有冷灰工业配色，使1U通用箱的涂层箱壳与上下金属护边在正常货舱视距具有清楚而克制的材质差别；不靠变亮或文字增加辨认。',
   'scope':parts(main_ids),'slots':['cmat_0002','cmat_0000'],
   'reuse':'supplies_S1 loose/secured各三件，原FBX/UV/贴图/货签；仅这些组件的私有材质实例，不能改共享MI影响托盘、搬运车或其它箱型。',
   'minimumDelivery':['一组推荐参数（原值/候选值/线性或sRGB口径/槽→组件白名单）','可编辑CPU材质场景和生成脚本，引用原网格不重交FBX','同机位同曝光原状/候选：F12全景及两处正常距离裁切，720p/1080p，总计不超过6组静态对照','只读检查：白名单、无新增槽/纹理、原几何/UV/贴图SHA不变；README列可见收益和仍待GPU项'],
   'acceptance':['仍能辨认矿料/配件货签，图集与文字完全不变','箱壳为涂层非金属；护边保留金属语义；不给全箱均匀污渍或高频噪声','正常视距材质层次有可观察收益，暗部保持轮廓，不能把阴影问题伪装成贴图问题','不改尺寸、轴心、网格、碰撞、装卸、绷带/绑带、灯光、曝光、UI'],
   'stop':['两次低成本参数尝试仍无正常视距收益：交结论停止，不强行出包','源身份或槽映射不一致立即停该件并记录','需要新纹理/改UV/几何/灯光时先交缺口，不扩大范围']},
 'fallback':{
   'id':'OPT-01-STRAP','goal':'同一1U固定箱的黄色绑带在F12中接近硬板，探索更符合柔性固定带的低光泽表面，同时保留固定/未固定视觉差异。不是几何缺陷判定。',
   'scope':parts(spare_ids),'slots':['cmat_0004'],
   'reuse':'同一batch_004源件、现有cmat_0004纹理；与主任务分开参数层，不等待主任务GPU。',
   'minimumDelivery':['一组参数候选及原值对照、6件白名单','同F12原状/候选两组静帧，参考主任务场景复用，不单独重建全船','检查几何/UV/绑带数量/原黄色识别语义保持'],
   'acceptance':['保持绑带存在/消失对固定状态的指示','不改带宽厚度路径、扣件、动画、碰撞或产生新文字','不新增微细织纹与mip负担；现有纹理足够则只交参数'],
   'stop':['证据不足或无收益就记录并停止','需要变更装卸/固定逻辑或包络则停止，不能靠改模型完成材质任务']},
 'materials':[dict(m,native=ref(LAB/'Content/Wayfarer/Runtime/Cargo/Materials'/('MI_'+m['id']+'.uasset'))) for m in d['materials'] if m['id'] in ('cmat_0000','cmat_0002','cmat_0004')],
 'runtimeParameters':{'Tint':'线性RGBA，源码原color来自导入快照；需说明转换','scalars':['Metallic','Roughness','Family','Broad','Stain','Variation','Patterned'],'shaderSource':ref(LAB/'Content/Python/import_ship.py'),'installerSource':ref(LAB/'Content/Python/install_runtime_cargo.py')},
 'sharedRules':['不写Unreal/Unity/存档/冻结包','参数优先：新增三角形0、槽位0、新贴图0；不改自发光/透明性','不制作长片，最多4线程/20%CPU/单任务，按项目预算入口','候选路径ART-OPT-01-cargo-surfaces-v1/candidate-p0；主/备分层，能完成后合并一次交付','不复用商业资产；美术判断由Claude，工程接入/实机验收由Codex','N374-01随下一实际UI-11交付，不并入本材质包']}
write(LAB/'Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main382.json',contract)
prompt='''先读 ArtRequests MAIN382、《玩家界面文案必读》和《美术资源与优化清单》，按 Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main382.json 开工。窗柱C′与NEED-06无作者返修，不重渲、不重包。\n\n主任务是完整的一组1U通用货箱材质：仅cpart_00455/456/457/463/464/465的cmat_0002箱壳、cmat_0000上下护边，复用现有网格、UV和纹理，改善正常F12视距的涂层/金属层次。备用项是同箱cpart_00470–475的cmat_0004六段固定绑带，保留黄色识别和固定状态，只探索克制的低光泽表面；与主任务独立，不用等GPU。具体源件、原生资产、槽位、实拍路径和完整SHA已在契约逐项给出。\n\n优先只交参数：不增面、不增槽、不增纹理，不动货签、文字、照明、碰撞或装卸。每项最多一组推荐方案，先低成本静帧判断，再完成参数映射、可编辑源和有针对性的检查。主任务最多6组同机位静态对照，备用最多2组；不做长片。若两次低成本尝试仍无正常视距收益，写结论停止，不为出包凑改动。另目录ART-OPT-01-cargo-surfaces-v1/candidate-p0，主备分层，合并一次交付；所有验证标记保持false。按既有CPU预算，持续记录日志。N374-01仍只随下一次实际UI-11交付合并。'''
(OUT/'claude-prompt.txt').write_text(prompt,'utf8')
entry='## MAIN382 · 窗柱/货签正式接入；货箱材质完整阶段（Codex，2026-11-06）\n\n执行MAIN381两份integration回执：仅定向接入已验C′窗柱、GP002实体货签及共享图集驻留，保留原件回退；普通客户端货运/航行与两档实拍通过后更新桌面，存档、Unity和作者冻结包不动。开工实际无游戏，GPU约9%；每次图形启动仍检查连续20秒门禁。\n\n**给Claude（本轮先行）**\n\n'+prompt+'\n\n'
for p in [LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md']:
 text=p.read_text('utf-8-sig'); pos=text.find('## MAIN381')
 assert pos>=0 and '## MAIN382' not in text
 p.write_text(text[:pos]+entry+text[pos:],'utf8')
print('MAIN382 contract and actionable primary/fallback prompt written')
