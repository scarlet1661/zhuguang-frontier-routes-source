"""Publish MAIN262 engineering handoff from independently measured evidence."""
from pathlib import Path
import hashlib,json,sys,math
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
E=LAB/'Automation/Evidence/World262-20261031';D=LAB/'Docs/ArtContracts'
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p0'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def prepend(p,title,body):
    t=p.read_text('utf-8-sig');assert title not in t,'Do not duplicate a completed handoff'
    if t.startswith('# ') and not t.startswith('## '):
        i=t.index('\n')+1;t=t[:i]+'\n'+title+'\n\n'+body+'\n\n'+t[i:].lstrip('\n')
    else:t=title+'\n\n'+body+'\n\n'+t
    p.write_text(t,encoding='utf-8')
def main():
    r=read(E/'engineering-review.json');assert r['passed']
    run=LAB/r['nativeEvidence'];s=read(run/'status.json');assert s['passed'] and s['productionUnchanged']
    source=read(KIT/'data/station-layouts.json');h=sha(KIT/'SHA256SUMS.txt')
    sources=['SourceData/RuntimeWorld/import-manifest.json','SourceData/RuntimeWorld/bindings.json','SourceData/StellarEnvironment168/contract.json','SourceData/StellarEnvironment168/production-handoff.json']
    sources+=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'+x+'.cpp' for x in ['WayfarerCharacter','WayfarerFlight','WayfarerWorld','WayfarerWorldStellar','WayfarerMechanisms','WayfarerGameRuntime','WayfarerSessionStellar','WayfarerSurfacePort']]
    contract={
      'task':'MAIN262 / ART-WORLD-02-P1','revision':1,'status':'approved-for-authoring-not-installation','p0Sha256Sums':h,
      'sourceSnapshot':{p:sha(LAB/p) for p in sources},'engineeringEvidence':{'path':(E/'engineering-review.json').relative_to(LAB).as_posix(),'sha256':sha(E/'engineering-review.json')},
      'scope':{'sites':['meadow','relay'],'productionCanStart':True,'currentDesktop':'MAIN259-r3','currentEditorModule':'MAIN238','noRuntimeOrSaveChangePermission':True,
        'preserve':['location IDs / frames / quantum gates','shared hangar and warehouse','K-01 geometry, door/stair/lift mechanisms and original contacts','Unity backup, player saves and every frozen author package'],
        'notThisMilestone':['new destinations or traversable station interiors','new crane gameplay, moving dishes or new flight rules','WORLD01 layer activation or normal-game installation']},
      'coordinates':{'sourceFrame':'station165 metres: x right, y outward through front hangar mouth, z up','siteToUnrealCm':[[0,100,0],[100,0,0],[0,0,100]],'siteToGameplayM':[[1,0,0],[0,0,1],[0,-1,0]],
        'fbx':'UnitScaleFactor=1 cm; import scale=1; preserve existing proven export-axis convention and supply axis witnesses / transform manifest. Do not apply the station conversion twice.',
        'assembly':'Per-piece local mesh plus one sourceToSite matrix; do not bake legacy global scene origins or astronomical coordinates. Keep identical pivot and slot order across LODs.'},
      'pieces':{},
      'crown':{'decision':'Keep both station-specific ApproachCrown shapes as optional independently loadable pieces. Crown + supports may be disabled without affecting hangar access or other modules. Not installed by this approval.',
        'preserveUpper':'Keep P0 crown body at y=38..41.5 m, bottom>=29.5 m and its reviewed silhouette. Add separate connection feet, not a lower enlarged whole crown.',
        'supportGeometry':'Use four measured flat-roof anchors per station. Supports may splay from x=±16 m to existing x=±22/24 m feet. No unsupported floating ends; no new roof holes or change to existing collision.',
        'limitedReserveException':{'onlyFor':'ApproachCrownSupport_*','prismsSiteM':[{'min':[-24.5,38,23.099999237060548],'max':[-15.5,41.5,30]},{'min':[15.5,38,23.099999237060548],'max':[24.5,41.5,30]}],
          'conditions':'Only these support pieces may enter original-assembly-preserve inside these prisms. No penetration below the measured roof top; roof contact tolerance 0..5 mm. Outside these prisms all original reserves remain unchanged. This is a geometry mounting allowance, not a real-world structural-strength certification.'}},
      'mounts':{p['id']:p['mounts'] for p in r['stations']},
      'signsAndBeacons':{'decision':'BerthSigns remains a logical group, but reuse the installed mouth/header; P0 tall sign posts are reference-only and are not to be duplicated in P1.',
        'text':'Submit face/pivot/normal and short station identity tokens only. Runtime depth-tested wording belongs to Codex; no baked button instructions, slogans or duplicate text.',
        'mouthSurfaceException':'Only header-bound NoCollision graphics/sign trim and beacon skins may enter the outbound reserve at the provided anchors; never a new solid spanning the flight opening. Face rectangles are limits, not instructions to fill the entire area. Maximum added depth 5 cm, keep below header top and above header bottom.',
        'colours':'Front left amber, right teal, consistent with FLIGHT01. Reuse existing beacon material family; emission scalar is engine-owned. No new point lights.'},
      'routes':{'baseline':'Current rules2 local gate (station x,y,z)=(0,300,0); session exits with yaw/pitch=0. Current flight turns toward the station, then reorients to yaw=0 during automatic docking. Do not treat P0 fixed nose-in G2 as the installed pose.',
        'frozenReference':r['nativeEvidence']+'/world262-native.json','simulation':'Two native local-arrival runs at the runtime 0.02 s step, current map and code, synthetic always-success writer only. No personal save read/write.',
        'continuousCandidateClearance':r['continuousYawFlightEnvelopeSiteM'],'clearanceScope':'Conservative all-yaw level-flight envelope through berth-to-50km corridor, including measured mechanism union and 0.5m padding/lateral drift; both P0 candidate OBJ sets have zero triangle intersections. Not a general pitch/roll/manual-detour or candidate Chaos sweep pass.',
        'existingReserves':'Keep all three MAIN168 revision2 authoring reserves, except the tightly listed support and visual header-mount allowances.',
        'rules3':'Still a candidate. P1 must not change the route or use a cinematic arc as a new collision contract. Actual P1 rotated/translated hull sweeps, door/stair/lift movement, docking and cargo tests remain integration gates.'},
      'camera':{'current':'Custom boom, not a USpringArm component: 22cm sphere on ECC_Camera from ship centre+(0,0,100cm), stops 23cm before the returned hit distance; current minimum boom clamp 100cm. Ship contacts ignore Camera; station blocking contacts participate.',
        'g2Result':'Both native 50Hz arrivals put the camera about 122.7m outward when the ship first crosses 95m. The author fixed nose-in camera at (18.24,72.44,11.92)m also does not hit the actual native hangar; being inside the broad assembly reserve is not proof of wall clipping.',
        'observedClamping':'Each run has 15 camera-clamped frames near the mouth; minimum boom about23.31m. No GPU visibility conclusion follows.',
        'decision':'Keep physical sweep/occlusion; do not disable collisions or move stations to frame the ship. For flight, implement a route/travel-direction chase default with smooth frame changes; user drag must override until explicit view reset. Dock inspection retains its independent orbit. This camera improvement is engineering-owned and not installed in MAIN262.',
        'newGeometry':'Opaque blockers need appropriate Camera collision on their reviewed proxies. Thin decorative text/light faces do not block. Test starts-in-solid, fast rotation, maximum zoom and contracted-boom view after P1 import; no blanket roof/ship hiding as a fix.',
        'artistViews':'Use native camera/ship frames for current-default diagnostics; proposed chase frames must be separately labelled. No need to repack P0 or fix its explicitly hypothetical frames.'},
      'collision':{'visualFBX':'NoCollision. Deliver separate closed box/convex proposals with site-space transforms and stable IDs; engineering installs them.',
        'reuse':'r4 collision proposals may be SHA-referenced where visual solid geometry is unchanged; re-evaluate new crown/supports and changed silhouettes. Existing 84 meadow /77 relay proxies are a baseline, not a forced re-authoring job.',
        'initialBudgetPerStation':128,'convexVertexBudget':64,'budgetMeaning':'Planning bounds, not a reason to fill open structures or discard necessary solid coverage; flag a specific exception before simplifying gameplay clearance.',
        'coverage':'Preserve ring holes, truss/door openings and accessible gaps. Decorations need explicit noCollision reasons; no giant invisible station AABB and no LOD-dependent collision loss.',
        'engineeringChannels':'Stable WorldStatic obstacle query, Camera Block on opaque masses, Pawn Block only on reachable solid surfaces. Validate current ship-query ignored-actor list and the legacy docking branch, which does not currently call the general hull-clearance callback. P1 must not bypass collision by relying on those legacy omissions.',
        'installationGate':'Candidate native sweeps must cover approach/departure plus rotations, manual interaction, doors/stairs/lift/cargo, and retain existing station contacts. Pending; cannot claim this from P0 triangle tests.'},
      'loadingAndLod':{'distanceStatus':'Initial isolated-candidate integration policy, not installed or GPU-tuned distances.',
        'prefetchSiteDistanceM':18000,'nearEnterM':6000,'nearExitM':8000,
        'distanceMeasure':'Distance to station origin for group admission; actual piece screen coverage for LOD. Reuse current SceneContext activation; keep other inactive-port collision off.',
        'readiness':'Show a complete ready near group, preserve far stand-in until ready; when leaving, restore stand-in before releasing the near group. Collision of any reachable solid must be ready before admitting the ship near it, independent of visual LOD. No empty interval or teleport into a newly loaded collider.',
        'frozenBuoys':'Existing FLIGHT01 400/1500/6000m ranges unchanged.',
        'lodBudgetsTriangles':{'meadow':[40000,24000,10000],'relay':[60000,32000,18000]},
        'budgetScope':'Per station including optional crown/supports, not per piece; upper bounds, not targets. LOD2 may reuse reviewed P0/r4 geometry where appropriate. Do not add hidden detail to reach a budget.',
        'screenSizeCandidates':[.35,.10],'switches':'Engine-owned per piece in isolated acceptance, hysteresis/dither only after material suitability checks; author does not bake distance switches. Preserve pivot, outer silhouette and material slot identities.',
        'largePieces':'Keep logical 12/13 groups. Mast/Hub and scattered pods/beacons may have spatial child chunks (aim <=160m along the long axis) without changing location or logical ownership. No full-station combined mesh.',
        'lodNotSafety':'Do not remove silhouettes, shared contacts or collision when visual LOD changes; actual thresholds/performance require GPU.'},
      'materials':{'reuse':'Use approved 006A/006B MI_AGP006_* industrial family, and existing greenhouse family where appropriate; do not fork K-01 materials or rebuild already valid textures.',
        'slots':'Stable semantic slots, normally <=4 per opaque piece. Glass/window/beacon surfaces may be separate visual children. Do not reorder across LODs.',
        'textures':'New maps only for an identified gap; normally <=2048 per shared material family. BaseColor sRGB, DirectX Normal linear, ORM linear (R AO/G roughness/B metal), emission mask linear. Include metadata and SHA.',
        'thinGeometry':'Declare intentional open sheets/transparent roles; avoid opposing duplicate coplanar polygons with two-sided glass. No blanket Nanite on glass, text or beacons. Emission/lighting final values belong to engineering GPU validation.'},
      'delivery':{'output':'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1',
        'order':['First only explicit blockers; no P0 repack requested','Meadow complete near modules and PBR/LOD/collision proposals','Relay complete near modules and PBR/LOD/collision proposals','Optional supported crowns; can ship as separable subgroups with both stations','Non-blocking small details last'],
        'required':['Chinese README with boundaries and changes first','editable relative-path .blend and generation tools','named FBX plus matching site-space triangle OBJ','assembly/pieces, pivot/slot/LOD/material mapping','mounts reference to this contract and SHA','collision proposal/coverage and intentional openings','reuse path+SHA and full FILELIST/SHA256SUMS','few current-default and separately-labelled proposed-chase CPU comparisons','readonly checker with external reports and nonzero failure exit'],
        'maxNewKeyframes':8,'keepFalse':['unrealVerified','gpuVerified','installed'],'noFrozenEdits':True,
        'doNotWaitFor':['final GPU LOD thresholds','camera implementation','WORLD01 final rendering polish'],'integrationStillGated':['WORLD01 first-slice readiness','P1 native geometry/collision validation','same-source GPU/manual-client acceptance before desktop deployment']}
    }
    for sid,station in source['stations'].items():
        contract['pieces'][sid]=[dict(id=p['id'],piece=p['piece'],proposedPivotSiteM=p['proposedPivotSiteM'],boundsSiteM=p['boundsSiteM'],decision='Keep logical boundary; sign/crown exceptions above apply') for p in station['proposed']['pieces']]
    cp=D/'ART-WORLD-02-near-stations-main262.json';write(cp,contract)
    receipt={'task':'MAIN262','status':'P0 CPU accepted; native reference geometry verified; P1 authoring released','package':str(KIT),'sha256Sums':h,'files':66,'hashEntries':65,'authorReadonlyChecks':'10/10','frozenUnchanged':True,
      'nativeReferenceVerified':True,'candidateUnrealImported':False,'gpuVerified':False,'installed':False,'authorBlockers':[],
      'reviewedImages':['previews/W02-1-keyframes.png','previews/W02-2-diagnostic.png'],'visualReview':'CPU images distinguish stations at medium/far distance; shared mouth dominates close approach. Keep separate optional identity crowns with real supports; no need to repack P0.',
      'contract':{'path':cp.relative_to(LAB).as_posix(),'sha256':sha(cp)},'nativeEvidence':r['nativeEvidence'],'engineeringEvidence':'Automation/Evidence/World262-20261031/engineering-review.json',
      'sourceProtection':{'entries':len(read(run/'production-before.json')),'productionUnchanged':True,'personalSaveAccessed':False,'unityTouched':False},
      'engineeringFollowups':['Implement travel-direction chase default respecting user orbit; CPU reserves are not occlusion tests.','Import P1 in isolation; include new collisions in real hull queries including docking; test manual pitch/roll and all independent mechanism combinations.','Only when GPU/player gate is clear, verify current-default/chase, crown/sign readability, glass, lighting, LOD and ready-group handoff.'],
      'desktop':'MAIN259-r3 unchanged','editor':'MAIN238 unchanged','currentGameplayChanged':False}
    write(D/'ART-WORLD-02-P0-main262-review.json',receipt);write(E/'review.json',receipt)
    prompt='''先读 ArtRequests MAIN262、`Docs/ArtContracts/ART-WORLD-02-P0-main262-review.json` 和 `ART-WORLD-02-near-stations-main262.json`。WORLD02 P0 的66文件与10项检查通过，Codex已补现装机库、50Hz进港和相机探针。暂无作者阻断，P0保持冻结，不重出；以后有明确小阻断才另目录定向修，完成立即回主项目，非阻断精修后置。

现在直接开始大项目 **ART-WORLD-02 P1：麦穗站＋远望站完整近景模块**。接受12/13逻辑分件，保持r4尺寸、地点框架和主体轮廓。麦穗站突出温室与货运中转，远望站突出通信桁架与补给；美术由你设计。按契约完成分件模型、共享PBR、三档LOD、独立碰撞提案及可编辑源，先交完整可接入两站，再做微小细节。超长桅杆/集散灯点可分空间子块，不合成整站大网格，不改机库、船、门梯和装卸。

两站进近冠保留为可单独关闭的候选。按新增14个挂点接站牌、信标与四脚支撑：实际屋顶顶面23.10m，冠体仍从29.5m起；只在契约指定的窄支撑区域例外进入保护体，不穿屋顶、不悬空、不扩大到航道。站牌复用现装门楣，不重建P0高位支架，不烘焙长说明或重复运行时文字。缺少实际GPU结论的照明、玻璃、相机和LOD阈值由Codex负责，不为概念镜头把整站挪位。

面数/槽位/贴图/碰撞/加载接口按MAIN262，不把上限当填满目标；未改r4几何和合格材料按路径＋SHA复用。碰撞保持孔洞、不得用整站大盒或随LOD消失。交新 `staging-p1`，含清单、只读检查器、相同机位CPU对照（默认与提议追尾分开）、中文README和明确待验项。不要重渲未改的历史图片。失败非零退出、报告只写包外，三个验证标记false。只用CPU后台，不弹窗、不占键鼠、不写Unreal/Unity/存档或冻结包，持续写共享日志和具体改进建议。此契约允许制作，不代表准许直接安装或发布。'''
    write(E/'claude-prompt.json',{'text':prompt})
    body='''[P0回执](ArtContracts/ART-WORLD-02-P0-main262-review.json) · [P1制作契约与14个挂点](ArtContracts/ART-WORLD-02-near-stations-main262.json)。66文件/65哈希一致，作者只读10/10；8张默认关键帧及2总表已审阅。暂无作者阻断，保持P0冻结，允许直接做P1主体。

接受麦穗12件、远望13件的逻辑划分；冠保留可选独立件，新增连接脚必须落在实测23.10m屋顶。已给每站1站牌、2信标、4冠脚挂点；门楣图形和冠脚仅有明确的局部保护体例外，其余保护体不变。保留现装机库、地点、船体、碰撞、门梯和装卸。

隔离NullRHI跑了两站50Hz局部进港和实际相机扫球、161姿态机构包络；当前船体的连续全偏航水平航道保守包络与候选几何无相交。95m处实际相机约在122.7m外，P0假定镜头进入保护盒不等于撞墙；靠门时原生相机确实缩至约23.31m。默认航行追尾改进由Codex做，未在本轮安装。任意俯仰/滚转、P1实际碰撞、所有独立机构组合、GPU仍待验，不能以此宣称已接入完整游戏。

桌面MAIN259-r3、Play MAIN238不变；个人档、Unity和冻结包未动。CPU包与原生参考通过不修改作者三个false。

**先小返修、再大项目，直接发给Claude：**

'''+prompt
    prepend(LAB/'Docs/ArtRequests.md','## MAIN262：两站P0已验收，释放P1完整近景制作（2026-10-31）',body)
    log='''- WORLD02 P0 66文件/65条SHA与689bfb9f…49f5a60一致，作者只读10/10，检查前后冻结包未改。已审默认8关键帧和2总表；无作者阻断，不重出P0。
- 固定普通令牌CPU宿主先留存源码/日志再执行工具审计；初轮20Hz留档，随后对齐实际50Hz航行步长重验。两站原生局部进港到泊位成功；每站15帧相机回缩，最短23.31m。95m处实测相机约(-7.93,122.70,11.92)m，不等于P0固定入港船姿(18.24,72.44,11.92)m；后者也没有现装碰撞命中。保护盒不是实体墙。未改运行时代码或相机。
- 从原生场景确认门楣与23.10m屋顶，给每站7个挂点；只允许指定冠脚和门楣薄装饰局部例外，不能改原门/墙/碰撞。连续全偏航水平航道（含机制包络与0.5m余量）对两站候选三角相交0；任意俯仰/滚转、候选Chaos、独立组合机构/装卸及GPU未通过，不扩大结论。
- 已写MAIN262回执与P1契约，确认12/13逻辑件、可选有支撑的冠、LOD/槽位/碰撞/初始加载策略；ArtRequests先小阻断后立即两站P1大项目提示词，未代发Claude。P0与全部作者标记保持冻结。
- 原生证据 `'''+r['nativeEvidence']+'''`，正式保护集合前后一致，普通令牌/0窗口/0端点，无输入/UAC/GPU；未读取个人存档。桌面MAIN259-r3、Play MAIN238保持。清理结果另记。'''
    prepend(ROOT/'Starship-Interior/docs/并行开发.md','## MAIN262 · 两站P0与现装参考验收完成，P1制作已放行（2026-10-31）',log)
    prepend(LAB/'README.md','## MAIN262：麦穗站与远望站P0已验收，P1可开始（2026-10-31）',
      '两站分件方案通过CPU审阅，已补现装机库14个挂点、实际进港/相机数据与P1制作接口。进近冠保留为独立候选，并须接到实际屋顶。暂无作者阻断，不重复P0。\n\n新空间站尚未安装；真实P1碰撞、任意手动姿态和GPU仍待验。桌面MAIN259-r3、编辑器Play MAIN238、个人档和Unity备用不变。\n\n[P0回执](Docs/ArtContracts/ART-WORLD-02-P0-main262-review.json) · [P1工程契约](Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json) · [Claude提示词](Docs/ArtRequests.md)。')
    print('MAIN262 receipt, P1 contract, ArtRequests and continuous logs written; no author/runtime asset change.')
if __name__=='__main__':main()
