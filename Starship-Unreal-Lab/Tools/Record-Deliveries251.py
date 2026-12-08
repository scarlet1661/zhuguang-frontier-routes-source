"""Finalize MAIN251 receipts and the existing shared handoff; never modifies author packages."""
from pathlib import Path
import sys,json,hashlib,importlib.util
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent;OUT=LAB/'Automation/Evidence/Deliveries251-20261030';DOC=LAB/'Docs/ArtContracts'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf-8')
def relative(p):return str(p.relative_to(ROOT)).replace('\\','/')
def ref(p):return dict(path=relative(p),sha256=sha(p))
def main():
 packages=read(OUT/'packages.json');native=read(OUT/'native-run.json');cpu=read(OUT/'combat-independent.json');gate=read(OUT/'gpu-gate.json')
 assert native['passed'] and native['pid'] is None and native['productionUnchanged'] and native['packageUnchanged'] and native['previousHostAssetsUnchanged'] and cpu['passed']
 results=[read(Path(native['evidence'])/(p+'-result.json')) for p in ('verify','reload')];assert all(r['passed'] for r in results)
 poses=[p for r in results for p in r['poses']];sockets=results[-1]['sockets']
 receipt=dict(task='MAIN251 / E250-01',date='2026-10-30',scope='fixed native import and independent process reload; not gameplay installation',
  package=packages['socket'],decision='E250-01 closed: required local position, +X forward and all original parent-chain oracle cases pass',
  importSettings=dict(import_uniform_scale=1,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False),
  sockets=sockets,maxLocalPositionErrorCm=max(s['positionErrorCm'] for s in sockets),maxLocalForwardErrorDegrees=max(s['directionErrorDegrees'] for s in sockets),
  maxChainPositionErrorCm=max(p['positionErrorCm'] for p in poses),maxChainForwardErrorDegrees=max(p['directionErrorDegrees'] for p in poses),
  nativeChecks=[dict(phase=r['phase'],count=len(r['checks']),passed=r['passed']) for r in results],
  preservation=['three LOD render buffers: positions, triangles, UV, normals and material sections exactly match MAIN250','MAIN249 cooked collision unchanged','old host assets and 12672 production protection entries unchanged','reuse.json author check passed; frozen P1-A remains the source for every unchanged resource'],
  advisory=dict(id='E251-N01',blocking=False,file='staging-p1-socket-fix/README.md and data/socket-fix.json',
   measured='native up=-Z; author predicted +Z',expected='Correct the statement in the next P1 handoff; no re-export or mesh changes for current G2',
   rationale='MAIN250 E250-01 and G2 constrain only position and forward. Keep full-transform roll unapproved for future asymmetric attachments; never silently compensate or claim identity rotation.'),
  gpuVerified=False,installed=False,authorFlagsUnchanged=True,originalFailureEvidencePreserved=True,
  toolIssues=['Sandbox WMI read denied; fixed ordinary-user host run used, not UAC','Two protected Unreal property reads corrected to get_editor_property','An extra uncontracted +Z-up assertion was separated from the original position/forward acceptance; the observed -Z remains explicitly recorded'],
  evidence=native['evidence'],next='Use fixed barrels only in isolated candidate integration. No need for another socket package. Remaining material/decal GPU, G5, D5/D7 and combat backend are not approved by this receipt.')
 receipt_path=DOC/'ART-GP-010-socket-main251-review.json';write(receipt_path,receipt)
 contract=dict(id='ART-COMBAT-01-visual-integration-main251',date='2026-10-30',stage='P1 CPU presentation and replay handoff; not authoritative combat',
  sourceP0=packages['combat'],socketReceipt=ref(receipt_path),
  supersedes='Only the specified target-placement/default-navigation presentation choices from MAIN241/UI04. All command, unknown, hold, event, save and navigation-resume semantics remain.',
  destination='Starship-Interior/artifacts/gameplay-art/ART-COMBAT-01-visual-integration-v1/staging-p1',
  rules={
   'C01-I01':dict(decision='amended-confirmed',condition='Known active encounter in seated/external view; no terminal/modal. No known source means ordinary UI, no assumed encounter.',
    behavior='Replace default always-open navigation body with compact response presentation, not a target overlay above an opaque page. Preserve the six existing navigation entries and C/X/E actions; move encounter:escape/defend into the existing intent dock. Same commands/conditions, one click, no new keys or operation.',
    engineeringBounds1080=dict(navigationEntries=[1508,32,1888,200],existingActions=[1508,212,1888,260],responseSeated=[874,635,1314,691],responseExternal=[874,834,1314,890]),
    explicitPages='Never forcibly close a player-opened page, modal or terminal. Its actual opaque bounds stay protected; hide any covered marker instead of inventing offscreen direction. Preserve page state and restore ordinary default navigation on encounter end; do not resume travel.',
    constraints='Fit two response buttons and one short state line/label in the dock without extra panels. Measure 720p font/button bounds; if this does not fit, report that exact conflict instead of shrinking below the existing UI type floor.'),
   'C01-I02':dict(decision='confirmed',classification='screen=on/off/behind is camera-frustum classification, never the reduced HUD safe rectangle',
    onscreen='Keep the projected centre and bounding size. Clip individual open-corner strokes against viewport and actual opaque UI/instrument masks. Do not shift the reticle, scale away its target relationship, or convert a partly clipped onscreen target into an arrow. If no strokes remain, hide it.',
    distance='Try below/above/right/left outside the box and outside protected rectangles. If the label does not fit, omit it; name remains only in threat strip.',
    arrow='Only true off/behind with finite known bearing. Preserve MAIN244 zero-vector unknown handling; no invented direction. Arrow and label must avoid opaque UI.',
    obsolete='The fixed right edge 1484 is not a physical frustum boundary after navigation compaction. Use viewport minus actual protected rectangles.'),
   'C01-I03':dict(decision='Codex runtime tuning, not author texture repair',status='CPU parameter candidate prepared; no live GP008 consumer or GPU brightness approval',
    nominalTracerCm=[400,10],maxCandidateWidthCm=60,minPixelsAt720=2,
    formula='widthCm=clamp(2*positiveCameraDepthCm*tan(horizontalFov/2)*(2*viewportHeight/720)/viewportWidth,10,60); retain 400cm length',
    intensity='Baseline Intensity=1. Alternative sqrt(10/widthCm) is only an energy-normalized A/B candidate; choose after GPU comparison. Do not raise global bloom/exposure.',
    invariants=['Enabled false by default; valid new event only','no changes to lifetime, firing rate, damage, colour ownership or event timing','existing depth test, hull/window and HUD masks retained','invalid/behind projection disables this sizing sample'],
    evidence=relative(OUT/'GP008-runtime-candidate.json')),
   'C01-I04':dict(decision='accepted limitation',behavior='Rear-mounted fire need not be visible through the cockpit. Keep shared threat and self-defense state plus existing V view switching; no x-ray effects or forced camera changes.'),
   'C01-I05':dict(decision='presentation-only',behavior='Known own-hull occlusion hides precise onscreen frame/tag, not the hull. Keep authority tracking/threat state unchanged; do not turn occlusion into offscreen direction or pretend tracking was lost.',source='Actual scene visibility when available; CPU P1 may use explicitly synthetic ray evidence. Missing visibility is unknown, not an assertion that the hull is clear.'),
   'C01-I06':dict(decision='keep; CPU only',note='Observed 3px dash difference is not actual Slate approval'),
   'C01-I07':dict(decision='defer GPU tint selection',note='CPU colours remain examples, no new faction rules'),
   'C01-I08':dict(decision='GPU pending',note='Use actual WFLighting and existing cockpit glass later, not author fill light or substitute glass as proof'),
   'C01-I09':dict(decision='confirmed',note='Finish notification once; C resumes on player request only')},
  implementationBoundary=dict(source='WFEncounterUI::Read/FCursor remains the readonly adapter',authority=False,liveHUDInstalled=False,liveFXInstalled=False,newSaveFields=False),
  regression=['S2-sea navigation cover and target under an explicitly opened page','S1/S3/S4-ext onscreen clipping without offscreen arrow','actual off/behind and zero/unknown bearing','partial/full own-hull occlusion without changing sensor track','pause, terminal, save failure and load baseline: no replay of held FX','ended: restore ordinary navigation display; no auto travel','1080p/720p: controls one click, readable fonts, instrument protected'],
  deliverables=['Reuse frozen P0 3D frames where geometry/light/camera did not change; do not rerender the entire scene unnecessarily','Editable P1 presentation source and readonly checker, both resolvable outside frozen directories','Deterministic five-beat synthetic replay/timeline plus pause/terminal/save-failure/end examples; explicit planned G2 identity','1080p and 720p first/third-person keyframes, same-camera before/after and per-pixel/rect occlusion evidence','Bindings/source/contract SHA, asset reuse exact paths+SHA, issues, README, manifest, FILELIST, SHA256SUMS'],
  restrictions=['CPU only, no Unreal/Unity/save writes','All events synthetic; no invented backend, damage, rate, final firing arc or save fields','All prior packages remain frozen; no extra socket FBX round needed','12 held shells stay P0; D5/D7/G5/cables/drives/feed remain pending','Nonblocking cosmetic polish after the complete primary handoff'],
  referencePolicy=ref(LAB/'Tools/Combat251Policy.py'),referenceFixtures=ref(OUT/'combat-policy-fixtures.json'),unrealVerified=False,gpuVerified=False,installed=False)
 contract_path=DOC/'ART-COMBAT-01-visual-integration-main251.json';write(contract_path,contract)
 review=dict(task='MAIN251 / ART-COMBAT-01-P0',date='2026-10-30',decision='CPU package accepted as P1 baseline; C01-I01/I02 require the new presentation policy before in-game installation',
  package=packages['combat'],authorChecks=14,independentChecks=len(cpu['checks']),independentPassed=True,
  reviewedImages=['S2-sea_720.png','S3-ext_720.png','S3-orb_720.png'],
  findings=dict(S2seaOldTargetCover=.958,S2seaCandidateOpaqueCover=0.,scope='CPU ID-pixel accounting and engineering rectangle policy, not final P1 artwork or Slate'),
  blockingAuthorMeshFixes=[],presentationWork=['C01-I01','C01-I02'],codexRuntimePending=['C01-I03 size/intensity actual GPU tuning','C01-I08 real cabin lighting/glass','full Slate target motion and safe masks','authoritative encounter/G1/G2 still not implemented'],
  advisory='E251-N01 native socket roll statement only; merge next handoff, do not re-export accepted forward/position',contract=ref(contract_path),gpuGate=gate,gpuVerified=False,installed=False,desktopUpdated=False,syntheticOnly=True)
 write(DOC/'ART-COMBAT-01-P0-main251-review.json',review)
 prompt='''先读本节、MAIN251炮口回执与ART-COMBAT-01-visual-integration-main251.json。E250-01位置、+X前向、全父子链和独立重开已通过，不再重复出炮塔包。只把“原生up为+Z”的预测勘误为实测-Z，写进新P1说明；当前G2只用位置/前向，完整滚转未冻结，不转网格、不动插槽来凑单位旋转。

小勘误后立即投入主要项目ART-COMBAT-01-P1：把首次自卫遭遇做成完整、可重复回放的双视角呈现交付。保留发现威胁→选择应对→自卫→脱离→结束等玩家C接管五段，以及暂停/终端/保存失败/恢复边界。事件全是合成，不做权威战斗或新增规则。

C01-I01按MAIN251收起默认常驻导航正文，保留六个导航入口和C/X/E既有操作，把脱离/自卫放进原应对区，原命令/条件、一次点击；用户主动打开的页面不强关。C01-I02屏内目标框保持真实投影位置，按实际UI/仪表遮挡裁切角线，标签无位就隐藏；只有真正屏外/后方且方向已知才画箭头。不把HUD安全区当屏幕边界，不移动相机或目标掩盖问题。本船已知遮挡时隐藏精确框，不透明化船体，也不伪造丢失跟踪。C01-I03是Codex的运行时尺寸/亮度调试，不重画GP008，GPU未验不要写亮度通过。

复用冻结P0总场景、GP007/008/009、UI04和已验炮口补包，未变3D背景直接按SHA引用，不整套重渲。交可编辑呈现源、可重复合成回放/镜头事件表、1080p/720p关键帧与同机位前后对照、按规则的遮挡和字体按钮检查、绑定与契约SHA、完整清单和边界说明，至新staging-p1。12个待工程壳体、D5/D7/G5等保持待定，不细化受限几何。全程CPU，不写Unreal/Unity/存档/冻结包，三个验证标记false，持续记日志；非阻断精修排在完整主要交付后，无需再次派工。'''
 top='''## MAIN251：炮口返修关闭；遭遇P0可作P1起点，立即推进整体呈现（2026-10-30）

[炮口回执](ArtContracts/ART-GP-010-socket-main251-review.json) · [P0审阅](ArtContracts/ART-COMBAT-01-P0-main251-review.json) · [P1正式接手契约](ArtContracts/ART-COMBAT-01-visual-integration-main251.json)。两包45/77文件与全部哈希一致，作者10/10、14/14通过。炮口实际原生复核与独立重开各32项通过，位置/前向全链误差约0.000070cm/0.000033°；三LOD缓冲/材质及MAIN249碰撞保持。原生up=-Z与作者预测不同，仅说明勘误，不要求重复改模型。

P0的导航遮挡和错误箭头已独立复现；MAIN251紧凑导航与投影裁切规则的CPU夹具通过，S2-sea不透明覆盖由95.8%降至0。该数字不是最终P1实机布局通过。GP008最小屏宽参数和亮度A/B候选已准备，尚未安装运行时FX；塔科夫PID55912仍运行，本轮未启动GPU，照明/玻璃/炮火和最终贴花待闲时复测。现装工程/桌面不变，所有作者包保持冻结。

**直接发给Claude的连续提示词：**

'''+prompt+'\n\n'
 ar=LAB/'Docs/ArtRequests.md';text=ar.read_text('utf-8-sig');assert '\n## MAIN251：' not in text;first,rest=text.split('\n',1);ar.write_text(first+'\n\n'+top+rest.lstrip('\n'),'utf-8')
 log=ROOT/'Starship-Interior/docs/并行开发.md';text=log.read_text('utf-8-sig');cut=text.index('## MAIN250 ·')
 done='''## MAIN251 · 炮口返修关闭，遭遇P0工程审阅完成；GPU因玩家运行暂缓（2026-10-30）

- 读取Claude两条新日志，起始HEAD9009399，既有未提交成果保留，本轮未提交。作者两冻结包45/77文件逐项一致，清单9f2656a0…75c4 / 3520ed69…27c0，作者只读10/10、14/14。回执和新P1契约在Unreal Docs/ArtContracts，ArtRequests顶部已给“小勘误→整段遭遇主要交付”完整提示词，没有代发外部消息。
- E250-01关闭：复用结束MAIN250宿主，在新/Game/Turret251只原生导入修正炮管，原缩放/轴向参数不变；实际验证与独立重开各32项通过。局部误差≤0.000015758cm/0.000013661°，10组双炮口全链≤0.000070219cm/0.000032979°。三LOD顶点/面/UV/法线/材质缓冲和MAIN249碰撞完全一致，旧宿主资产及12672生产保护项不变；没有手工旋转插槽补偿。
- 新观察E251-N01：原生up=-Z，作者模型预测+Z不准确。原E250/G2只规定位置和前向，故不把额外滚转当阻断，不要求再出FBX；下一P1说明勘误，未来非对称全变换挂接需另定roll。不宣称原生旋转单位矩阵。原先额外+Z断言失败证据保留，按契约拆分后重开复核通过。
- COMBAT-P0作为P1起点接受。独立ID像素及政策夹具99项通过，重现S2-sea导航覆盖95.8%、S1/S3/S4屏内错误箭头；新的紧凑导航矩形CPU遮挡0%，角线原位裁切，主动页面与船壳遮挡不变箭头。此为工程参考而非已安装Slate。GP008候选按真实相机深度/FOV把曳光宽限10–60cm、长400cm不变，720p目标2px；Intensity1与能量归一备选待GPU，不改原贴图或发射规则。
- GPU门禁：EscapeFromTarkov.exe PID55912仍运行，本轮未启动GPU或操作用户游戏。真实WFLighting/玻璃/炮火、候选SizeCm/Intensity、MAIN250最终贴花及动态LOD仍待验，正式工程MAIN238、桌面MAIN233-r2保持。本轮没有新增GPU画面，作者CPU图不是实机。
- 工具修正留证：沙箱WMI读取拒绝后使用固定普通用户NullRHI入口，无UAC；两次受保护属性读取API错误已改get_editor_property；布局首轮仍带旧page_group导致5.54%余遮挡，按既定迁移到应对区删除旧矩形后通过，不放宽标准。全部失败/成功证据在Automation/Evidence/Deliveries251-20261030；没有作者源、存档或Unity写入。
- 自有原生进程已结束，无后台常驻验收。收尾清理仅固定结束宿主本轮可再生缓存，实际清理量见该证据目录completion.json；保留Content、二进制、源、合成数据、原始失败/成功和回退。

'''
 log.write_text(done+text[cut:],'utf-8')
 rd=LAB/'README.md';text=rd.read_text('utf-8-sig');first,rest=text.split('\n',1)
 intro='''## MAIN251：炮口插槽已通过；遭遇整体呈现尚未安装

炮口补包已通过原生导入、全父子链和独立重开。首次遭遇P0已审阅，P1采用紧凑导航、屏内目标裁切框；CPU预演不等于实机。工程MAIN238、桌面MAIN233-r2保持，战斗后端与新HUD尚未启用。

**GPU待验：**游戏进程运行时暂缓。队列包括MAIN250最终贴花、完整舱内照明/玻璃、GP008尺寸亮度及首次遭遇双视角HUD；先确认无玩家且持续空闲，再用隔离普通令牌无窗口入口验收。结果见[MAIN251回执](Docs/ArtContracts/ART-COMBAT-01-P0-main251-review.json)，Claude继续主任务见[ArtRequests](Docs/ArtRequests.md)。

'''
 rd.write_text(first+'\n\n'+intro+rest.lstrip('\n'),'utf-8')
 write(OUT/'review.json',dict(task='MAIN251',socketReceipt=relative(receipt_path),combatReceipt=relative(DOC/'ART-COMBAT-01-P0-main251-review.json'),contract=relative(contract_path),gpuDeferred=gate,installed=False,desktopUpdated=False,productionUnchanged=True,personalSaveAccessed=False,authorSourceModified=False))
 print('MAIN251 receipts, P1 contract, shared log, ArtRequests and GPU queue written.')
if __name__=='__main__':main()
