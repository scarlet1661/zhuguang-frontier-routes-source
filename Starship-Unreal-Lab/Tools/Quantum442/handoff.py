"""Record the independent P1 review and the next bounded author phase."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Quantum442'
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from shared_markdown import insert_before
from handoff import record
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-14-quantum-chain-v1/staging-p1'
H='ba26a2e8bea41584216ab26eff848989603f73ae948388c48fdfa5371d6dae0c'
assert sha(P/'SHA256SUMS.txt')==H
probes=json.loads((E/'adapter-probes.json').read_text('utf-8'))
assert [r['id'] for r in probes['rows'] if not r['passed']]==['local_depart','unknown_chain','invalid_index','null_eta']
manifest=json.loads((P/'manifest.json').read_text('utf-8-sig'));refs=[]
def verify_refs(x):
    if isinstance(x,dict):
        if 'path' in x and 'sha256' in x:
            p=Path(x['path']);p=p if p.is_absolute() else ROOT/p
            assert p.resolve().is_relative_to(ROOT.resolve()) and sha(p)==x['sha256'],str(p)
            refs.append({'path':str(p),'sha256':x['sha256']})
        else:
            for v in x.values():verify_refs(v)
    elif isinstance(x,list):
        for v in x:verify_refs(v)
verify_refs(manifest['reusedByPath'])
sources=['Private/WayfarerClientHUD.cpp','Private/WayfarerInterface225.cpp','Public/WayfarerInterface225.h','Private/WayfarerTransitPresentation.cpp','Private/WayfarerRoutePreview.cpp','Private/WayfarerStellar.cpp','Private/WayfarerCatalog.cpp']
sourceHashes={str(Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')/n):sha(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'/n) for n in sources}
repairs=[
 {'id':'E442-01','files':['adapter.js','field-mapping.json'],'metric':'HasTransit=false / Docked=false local flight','actual':'停靠、可启航','expected':'ui.docked <- WFUI225::FSnapshot.Docked; ui.modeId <- ModeId. HasTransit is not a docking flag. Unknown docking/mode does not invent a command.'},
 {'id':'E442-02','files':['adapter.js'],'metric':'QuantumLegCount=0 or QuantumLegIndex=-1; eta=null','actual':'Unknown chain invents a current first quantum leg; null ETA becomes 0','expected':'Count 0: hide strip, endpoints only. Invalid index: no current leg. ETA only finite number >=0; otherwise -1/hidden.'},
 {'id':'E442-03','files':['quantum-sample.html','slate-params.json','field-mapping.json'],'metric':'Existing service layout is 380 SU, not 516; destination choices only while docked','expected':'Use fixed 380 SU outer / 352 SU inner, right/top 32, padding14, existing DPI scale. Preserve scroll and 720p clearance. Flight overview read-only in transit; no switchable destination list. Only recapture the changed overview 720/1080; other approved art referenced.'}]
answers={
 '1':'采纳替换route-plan航程说明；最多六行，当前/下一段/终点不被折叠。未知链仅起终点。在途读取当前保存计划，停靠读取所选路线预览。',
 '2':'MAIN441 r2普通1080实测为制动；Phase=braking/QuantumPhase=cruise，量子持续。手动只在实际安全退出后。',
 '3':'ClientHUD固定380 SU，右上32、内边距14，内宽352；1023/1025行两种容器共宽。乘现装DPI缩放，非固定屏幕像素。航行中展开船务不显示港口可切换名单（944行Dock非空条件）。',
 '4':'RouteRow调用WFRoutePreview::Query(origin,destination,RapidQuantumCandidate).quantumSeconds，ceil；充能+巡航+退出，不含当地起降/装卸。缺值隐藏，不抄算法生成假读数。',
 '5':'preQuantumPhase=null，整段制动ETA=null，航段专名=null（使用量子N）。X显示引用ShowBrake=UI.Auto||Speed>.5||ManualThrustActive；实际可执行由现有stop守卫/Blocked/只读存档共同决定，工程尚无单一只读canStop快照。作者enabled输入缺失不猜。Interrupted只消费FCursor返回的真实事件，不因Mode=manual合成；C/暂停/读档/切视角不补播。',
 '6':'采纳三态SVG对应Slate几何；使用非字体图元，保留灰度区别。源标记不需重做。'}
receipt=LAB/'Docs/ArtContracts/ART-UI-14-quantum-chain-main442-review.json'
write(receipt,dict(task='MAIN442',package=str(P),packageSha256sums=H,status='包完整；六图人工审阅与部分布局采纳；适配器和真实面板约束需最小增量，尚未接入',
 installed=False,unrealVerified=False,gpuVerified=False,gameplayEnabled=False,authorReportedChecks=63,authorChecksRerun=False,
 independentEvidence=str(E/'adapter-probes.json'),independentEvidenceSHA=sha(E/'adapter-probes.json'),blockingAuthorRepairs=repairs,answers=answers,
 reviewedImages=[{'path':str(p),'sha256':sha(p),'kind':'CPU author mockup, directly inspected'} for p in sorted((P/'frames').glob('*/*.png'))],
 reusedReferences=refs,sourceHashes=sourceHashes,allowedNext='先UI14 P2最小修，再UI15 F1目的地空间关系预览；备用三类地点小标记，不改M舰内导览。'))
contract=LAB/'Docs/ArtContracts/ART-UI-15-destination-overview-main442.json'
write(contract,dict(task='MAIN442',status='author-proposal-authorized',gameplayEnabled=False,installed=False,unrealVerified=False,gpuVerified=False,
 primary={'goal':'让扩展后的八地点关系可理解，保留已有F1选港流程','scope':'现有F1航线与船务内只读空间预览，380SU宽；固定斜投影区域总览+选定区域局部放大；不动M舰内导览。',
 'data':'WFCatalog::Places + WFStellar::Locations/Bodies + WFRoutePreview::Query；坐标单位m，直接求值现有表达式；记录出处SHA，不搬动任何地点。',
 'states':['启明附近选港','外缘目的地','在途只读'],'delivery':['一份可点击HTML和可编辑SVG','字段映射与位置/范围数据JSON','每状态720/1080各一图，共最多6张'],
 'guards':['沿用port:<id>/travel/stop及当前禁用条件，不新增操作','在途不显示可切换港口名单','没有实际航线数组时仅突出两端，不画成已规划路线','同一数量只在决策位置显示','局部比例与总览分开，不将示意缩放冒称真实比例'],
 'excluded':['自由旋转三维地图','新星系/轨道/跳点/键位','存档、导航规划与玩法改写','模型、套装贴图、视频、GPU']},
 backup={'goal':'三类小型地点标记','scope':['空间站','地表港','开采点'],'reuse':'现有UI图形/青绿琥珀体系，现有足够则引用','deliver':'SVG及小尺寸/灰度一张核对板；不新做位图图集'},
 acceptance=['两档读得出当前所在和选中目的地','保留三维坐标差异和局部地点，标签无重叠','不挤占现有操作按钮/驾驶保护区','只有已给数据才能标秒数或具体航段','主项完成即交，最多两次无收益停止'],
 output='Starship-Interior/artifacts/gameplay-art/ART-UI-15-destination-overview-v1/source-p0 + staging-p0',sourceHashes=sourceHashes,
 cleanup='仅本轮可再生临时与重复产物；保留编辑源、交付、唯一证据、存档、Unity、冻结包。'))
prompt='''先读MAIN442回执和ART-UI-15-destination-overview-main442.json。UI14冻结包不改。
先新目录完成E442-01～03：停靠读ui.docked/现装Docked、当地模式读ModeId；未知链不造第一段、Index=-1不亮第一段、null ETA隐藏；船务按380 SU/内宽352/右上32/内边距14，航行中不出现可切换港口名单。反例Quantum442/adapter-probes.json。复用其它原图，只补变动总览的两档图。制动、未知字段和六项决定详见回执answers。
主要阶段：F1航线与船务内的八地点空间关系预览。现有M是舰内导览，不占用。用Stellar Locations/Bodies和Catalog现装八地点、两天体，固定斜投影总览+局部放大；选港仍走现有按钮，在途只读。未知路线只突出两端，不编造跳点/轨道。交一个HTML+SVG+字段/位置来源表，三状态各两档共最多六图，不加说明段落、页面、键位、3D模型、视频或GPU。
备用：空间站/地表港/开采点三枚小SVG，复用现有体系、小尺寸和灰度可分；现有够用直接引用。主项完成即交，最多两次无收益停止。作者源码/包/正式工程/Unity/存档保持，清理本轮可再生产物。N374-01仍等实际UI11交付。'''
(E/'claude-prompt.txt').write_bytes(prompt.encode())
block='''## MAIN442 · UI14增量审阅与目的地空间预览（Codex，2026-11-10）

已在聊天先给完整提示词。UI14 staging-p1 ba26a2e8…共28文件完整，六张两档CPU玩家图直接审阅，P0引用按SHA核对；不重跑作者63项或P0旧66项，不称Unreal/GPU/安装通过。独立六个边界探针中，制动保留层/暂停抑制通过；当地飞行误判停靠、未知链/无效索引造第一段、null ETA显示0重现，另按现装380SU/352内宽修正516示意及在途港口名单。E442-01～03、六项答复见ART-UI-14-quantum-chain-main442-review.json。

给Claude：先UI14新目录最小返修，随后UI15现有F1航线与船务的目的地空间预览完整阶段；备用三类地点小SVG。M保持舰内导览，不误称已有星图。只用现装八地点/两天体，固定区域总览+局部放大，现有选港/守卫不变，在途只读；最多六张增量CPU图，无新页面/键位/轨道/模型/GPU。契约ART-UI-15-destination-overview-main442.json；完整提示词Quantum442/claude-prompt.txt。主项完成即交，不为等待工程重复渲染。N374-01仍合并下次实际UI11。

工程MAIN441继续普通客户端实际验收：r2的1080流程通过，量子/制动仪表正确；地表初入量子被近景地形/大气遮住，尚未视觉通过或发布。该工程项不转嫁给作者重画。桌面现仍437。存档未访问，Unity/冻结包保持。
'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN441 ·',block,identity='## MAIN442 ·')
record(P,H,receipt=receipt)
print('MAIN442 receipt, bounded author contract and shared log written; frozen author files untouched.')
