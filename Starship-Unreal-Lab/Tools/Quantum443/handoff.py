"""Targeted CPU receipts and bounded next author phase; never edit author deliveries."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Quantum443'
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from shared_markdown import insert_before,atomic_write
from handoff import record
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
art=ROOT/'Starship-Interior/artifacts/gameplay-art'
p2=art/'ART-UI-14-quantum-chain-v1/staging-p2';p0=art/'ART-UI-15-destination-overview-v1/staging-p0'
h2='7a50fad5305e20f5faf8b1eeb3ec37c820a6d01b1d7142b9437075b59c6b2475';h0='41f608d954ae60f4a12f1b9955c02af3814de84e6b3021ee2b8198042ecf25c3'
assert sha(p2/'SHA256SUMS.txt')==h2 and sha(p0/'SHA256SUMS.txt')==h0
assert read(E/'adapter-probes.json')['passed'] and read(E/'spatial-probes.json')['passed']
refs=read(p2/'manifest.json')['reusedByPath']
for r in refs:assert sha(ROOT/r['path'])==r['sha256']
source=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
paths=['Public/WayfarerTransitPresentation.h','Private/WayfarerTransitPresentation.cpp','Private/WayfarerInterface225.cpp','Private/WayfarerRoutePreview.cpp','Private/WayfarerStellar.cpp','Private/WayfarerClientHUD.cpp']
sources={str(source/x):sha(source/x) for x in paths}
def images(p):return [dict(path=str(x),sha256=sha(x),kind='author CPU design, directly inspected; not native Shipping') for x in sorted((p/'frames').glob('*/*.png'))]
base=dict(task='MAIN443',installed=False,unrealVerified=False,gpuVerified=False,gameplayEnabled=False,sourceHashes=sources)
r2=LAB/'Docs/ArtContracts/ART-UI-14-quantum-chain-main443-review.json'
write(r2,dict(base,package=str(p2),packageSha256sums=h2,status='资源与CPU增量通过；E442-01/02/03关闭；尚未接入引擎',
    authorReportedChecks=44,authorChecksRerun=False,closed=['E442-01','E442-02','E442-03'],blockingAuthorRepairs=[],
    independentEvidence=str(E/'adapter-probes.json'),independentEvidenceSHA256=sha(E/'adapter-probes.json'),reviewedImages=images(p2),reusedReferences=refs,
    integration=['Use engine permission guards for every action; an author display adapter never authorizes travel/save/stop.',
                 'Keep unknown subphases/ETA/names hidden. Copy no synthetic seconds or clock.',
                 'Same-binary Slate and actual transit verification remain pending. Existing 720p panel font size is an engineering/design followup in UI15 P1, not a new P2 repack.'],
    allowedNext='UI14 P2冻结，不重出；继续UI15可读性与直接接入稿。'))
repairs=[dict(id='E443-01',files=['overview-adapter.js','destination-overview.html','destination-overview.svg'],
    actual='FONT=15 SU; 720p地点名约10px，图例14 SU约9.3px。两档图直接审阅，720p正常大小难读。',
    expected='720p地点名/当前港/目的地至少14px（当前缩放21 SU）；次要图例/标尺至少12px（18 SU）。不靠放大图片或缩字过检查。'),
    dict(id='E443-02',files=['destination-overview.html','field-mapping.json'],
    actual='六行航段正好用尽底部100 SU留白，放大文字后原固定高度排版无余量。',
    expected='内容区可滚动，主操作固定/独立于滚动内容，不被遮住；无溢出/重叠。保留380外宽、352内宽与右上32/内边距14。不得裁掉地点或把选港/启航改成新命令。')]
origin=dict(name='ui.origin',type='nullable stable place ID',
    source='G.TransitPresentation().Origin when snapshot.HasTransit && snapshot.Valid; assigned from decoded P.Route.Origin in WayfarerTransitPresentation.cpp:31',
    dockedSource='G.Flight.State.Dock when nonempty and WFCatalog::FindPlace succeeds',
    destination='Transit snapshot.Destination for an admitted active stellar route; otherwise G.Flight.Destination for selected preview',
    display='WFEconomy::PortName(id) or Catalog name only at rendering; do not reverse-map UI225 localized Destination/Origin text',
    refresh='Recompute on dock/route/selected destination/session changes; on pause keep static endpoints. Invalid source hides the origin/current marker.',
    unknown='No stellar transfer and no dock: origin=null for this preview. Do not infer from old port or label.',
    save='read-only; no new save fields')
r0=LAB/'Docs/ArtContracts/ART-UI-15-destination-overview-main443-review.json'
write(r0,dict(base,package=str(p0),packageSha256sums=h0,status='坐标与显示方案采纳；720p可读性及放大后布局需P1完成，尚未接入',
    authorReportedChecks={'main':42,'marks':19},authorChecksRerun=False,blockingAuthorRepairs=repairs,reviewedImages=images(p0),
    independentEvidence=str(E/'spatial-probes.json'),independentEvidenceSHA256=sha(E/'spatial-probes.json'),
    answers={'placement':'采纳名单下、航段总览上；超高只滚动内容，不能挤小字体或藏主动作。',
             'readability':'10px不作为正式基准；按E443-01提升。',
             'origin':origin,
             'regions':'采纳3/1/1/3，仅为显示归组；固定成员映射，不成为地点/星系/航路规则，不写存档。',
             'routeAndShip':'首版不补；两端空间关系已足够服务选港。真实路线数组/在途位置若后续需要，由工程另给只读快照，作者不得推算。',
             'marks':'三枚几何采纳作为资源储备，不重画。当前/目的地形状优先；本轮不强行将类型和状态叠在一枚标记内。'},
    marksBoard={'path':str(p0/'marks/place-marks-board.png'),'sha256':sha(p0/'marks/place-marks-board.png'),'directlyInspected':True},
    allowedNext='一次完整UI15 P1可读性与实际接入稿，最多六图；备用标记已齐，直接复用，不再转换或重包。'))
contract=LAB/'Docs/ArtContracts/ART-UI-15-destination-overview-main443.json'
write(contract,dict(base,status='author-p1-authorized',previousContract=str(LAB/'Docs/ArtContracts/ART-UI-15-destination-overview-main442.json'),
    review=str(r0),primary={'goal':'F1空间预览成为720p可读且主操作可达的接入稿','fixes':repairs,'originBinding':origin,
        'scope':'现有F1船务页；选港、航段、暂停与在途守卫不变。不新增页面/键位/玩法/存档/模型/航线或船位。',
        'minimumTextSU':{'placeNamesIncludingList':21,'legendAndScale':18},
        'delivery':['source-p1 / staging-p1，一份HTML、SVG、只读适配器、Slate布局与字段表',
                    '从近区/外缘/在途/六行长链选最多3个独立版式，每档最多3图；不逐状态出图',
                    '只测本次文字/滚动/操作区与ID绑定增量，旧空间坐标/标记证据按SHA复用'],
        'acceptance':['720p100%比例能读地点名，目标不靠旁注辨认','滚动内容不盖主动作，点击和选港仍由原命令执行',
                      '六行长链和未知值不溢出；暂停/读档不造位置或重新开始时钟'],
        'stop':'一次完整候选，最多两次无收益停止；没有阻断不再微调/重渲。'},
    backup={'state':'already-delivered','source':str(p0/'marks'),'action':'直接引用原几何JSON/SVG/SHA；不再画图、转换或新增无意义检查'},
    engineeringPending=['MAIN441普通量子r4实拍发布','实际Slate字体、滚动与保护区验证'],
    cleanup='仅本轮可再生产物；保留源/冻结包/唯一证据/存档/Unity。'))
prompt='''先读MAIN443两份回执与ART-UI-15-destination-overview-main443.json。UI14 P2六个原反例通过，E442-01～03关闭，保持冻结，不重出。
主要阶段：UI15另开source-p1/staging-p1完成F1可读版和直接接入稿。380/352 SU与32/14边距保留；720p地点名（含名单和图内）至少14px，即21 SU，次要图例/标尺至少12px，即18 SU。内容可滚动，主要动作独立可达，不能缩字或裁地点来塞六行链。保留既有选港/启航/制动命令及守卫，不新增键位、页面或玩法。
出发ID读有效TransitPresentation().Origin（P.Route.Origin），停靠读Flight.State.Dock；在途目的地读snapshot.Destination，停靠预览读Flight.Destination。不要从中文名称反查；无有效航程/停靠则出发ID未知。3/1/1/3只作显示分组，空间坐标不改；本轮不补航线/飞船在途位置，不猜秒数。
交HTML/SVG、布局参数、只读适配器和字段映射；近区/外缘/在途/六行长链选最多3个版式，720/1080最多六图，只测增量。已有三类标记JSON和SVG已可复用，备用已完成，不再转换/重画/重包。最多两次无收益停止；不做视频/GPU，清理可再生产物，保护源、冻结包、存档和Unity。N374-01仍随实际UI11交付。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf-8'))
block='''## MAIN443 · UI14返修关闭与空间预览可读版（Codex，2026-11-10）

上轮实际增量为MAIN442审阅/契约、MAIN441 r4封包与废弃程序清理；本轮首查无用户游戏但GPU44.295%，没有启动或重复封包实拍。UI14 P2与UI15 P0随后由用户确认交付。候选身份7a50fad5…24文件、41f608d9…29文件均只读完整性通过。

UI14只复测保留六反例，全部通过；两张新增CPU图直接审阅，380/352布局与在途名单修正采纳，E442-01～03关闭。UI15八地点坐标与现装表达式零差、五个ID/未知边界通过；六张CPU图与标记板直接审阅。预览位置和3/1/1/3显示归组采纳；720p约10px地点名不满足正常阅读，E443-01/02要求21SU地点名/18SU次要字和可滚动内容、独立可达主动作。两个包均未安装、未Unreal/GPU验证，不把CPU样板当实拍。

已先在聊天给Claude完整提示词：只做UI15 P1完整可读接入稿，出发ID从有效TransitPresentation().Origin读取；无有效来源隐藏，不从中文港名反查。不补路线或船位、不改坐标/导航/存档。三枚备用标记几何已齐，直接引用，不做重复转制。每档最多3图；契约及两回执见ArtContracts main443，提示词Quantum443/claude-prompt.txt。N374-01不扩入本轮。

MAIN441 r4继续原SHA等待空闲，桌面/编辑器437不变；不改封包源以便复用候选。本轮只新增小型CPU证据和接入契约，无后台常驻测试，无需额外清大型产物。存档、Unity、作者源与冻结包保持。
'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN442 ·',block,identity='## MAIN443 ·')
# This is a current-task pointer, not a replacement of the historical art checklist.
listpath=LAB/'Docs/美术资源与优化清单.md';raw=listpath.read_bytes();head=raw.split(b'\r\n\r\n',1)[0]+b'\r\n\r\n'
current='MAIN443当前作者任务：UI14 P2增量通过，E442-01～03关闭，不重出。UI15 P0坐标/方案采纳，下一主要阶段按main443契约做720p可读版与直接接入稿；三枚备用标记已齐，直接引用，不为占时转换重包。最多六图、仅增量检查，MAIN441工程实拍/发布仍独立等待GPU。\r\n\r\n'.encode('utf-8')
if current not in raw:atomic_write(listpath,head+current+raw[len(head):],expected=raw)
record(p2,h2,receipt=r2);record(p0,h0,receipt=r0)
print('MAIN443 CPU receipts, interface decisions and bounded next stage recorded; packages unchanged.')
