"""Record accepted MAIN562; keep the five-stage art goal active."""
import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior'
E=L/'Automation/Evidence/Station562';N=L/'Automation/Evidence/Station559'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())

installed=read(E/'normal/installed.json');accepted=read(E/'normal/acceptance-verified.json');desktop=read(E/'desktop-installation.json')
assert installed['installed'] and accepted['passed'] and desktop['version']==562
assert desktop['executableSha256']==accepted['exeSHA256'] and not desktop['personalSaveAccessed']
main,signs=read(N/'main-review.json'),read(N/'signs-review.json')
receipt=L/'Docs/ArtContracts/ART-WORLD-09-outer-hub-interior-main562-review.json'
write(receipt,dict(task='MAIN562',authorTask='MAIN559',status='accepted',
 packages=[dict(path=r['package'],sha256sums=r['packageSHA256'],authorRework=[]) for r in (main,signs)],
 engineeringVerification=dict(unrealVerified=True,gpuVerified=True,installed=True,authorFlagsUnchanged=True),
 evidence=[ref(p) for p in [N/'main-review.json',N/'signs-review.json',N/'native-main/assets.json',N/'native-signs/assets.json',E/'floor-calibration/assets.json']],
 ordinary=ref(E/'normal/acceptance-verified.json'),observations=ref(E/'visual-observations.json'),
 originals=ref(E/'originals-for-claude.json'),desktop=ref(E/'desktop-installation.json'),
 scope=dict(changedInstances=15,privateMeshes=14,privateTextures=7,privateMaterialInstances=6,addedTriangles=576,
            originalSolidCount=47,contactCount=34,resolutions=[720,1080],currentOriginals=12),
 integration=dict(assembly=str(L/'Content/Station434/Data/assembly.json'),privateAssets='/Game/Station434/Finish559',
  privateFloorTint=[4,4,4],sourceReview='MAIN559 accepted geometry/texture/slot evidence reused; only floor MI parameter calibrated in engineering.'),
 rollback=dict(program=installed['rollback'],assembly=str(L/'Content/Station434/Data/assembly-before559.json'),
               sourceChanges=str(E/'source-changes.json'),originalAssetsRetained=True),
 firstPass=dict(evidence=str(L/'Automation/Evidence/Station560'),visualPassed=False,
                reason='Too-dark reused floor and incomplete sign framing; all evidence retained.'),
 limits=['Static ordinary-client visual comparisons, not a motion-shimmer or uncapped FPS benchmark.',
         'Distant unlit approach passage remains an existing lighting limitation; no lights or exposure changed.',
         'Editor binary and distribution ZIP were not rebuilt.'],
 protection=dict(personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,
                 collisionChanged=False,lightsChanged=False,exposureChanged=False,gameplayChanged=False,osInput=False),
 next=dict(stage=2,task='MAIN561',contract=ref(L/'Docs/ArtContracts/ART-WORLD-10-outer-hub-exterior-main561.json'),
           authorInstruction='Continue the already assigned exterior main cluster and two-platform backup. Do not rerender/repack accepted interior.'),
 longTermGoalComplete=False))
block='''## MAIN562 · 北辰站内墙地与导向通过并发布（Codex，2026-11-15）

MAIN559主项f6f1f9ff与导向7f361847通过：15实例/14私有网格、7贴图、6私有MI，新增576三角均在47原实体内；24实例布局、34碰撞盒、门窗/服务点、原灯光曝光和工业港不变。原始FBX与隔离重开证据复用，只补一项地坪私有Tint校准及受影响画面。

首轮MAIN560普通12图保留且明确未获画面通过：地坪过暗，回望裁掉两块牌。工程仅将复用地坪MI的Tint=1改4（线性中值约0.25–0.29），无贴图/几何变化；入口移到通廊内、回望后退以完整观察导向，同对照机位保持一致。MAIN562两档三机位12张原图已直接审阅，具体收益与限制见visual-observations.json；不把远端原有暗通道、全角度/帧率/运动闪烁称为完成。

普通MAIN562已按程序白名单更新桌面与本机可玩版，原快捷方式字节和存档参数保持；个人档未访问、Unity和冻结包未改。回退见Station562/normal/installed.json。正式接入回执ART-WORLD-09-outer-hub-interior-main562-review.json；两档原图/SHA：Automation/Evidence/Station562/originals-for-claude.json。作者无需返修、重渲或重包；继续既有MAIN561北辰进近/泊位完整样段，备用两平台表面。长期目标仅第一阶段完成，其余阶段仍active，不重复已过船体或玩法。

'''
for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):md.replace_section(p,'## MAIN562 ·','## MAIN561 ·',block)
p=L/'Docs/美术资源与优化清单.md';old=p.read_bytes();s=old.decode('utf8').replace('\r\n','\n')
head,sep,tail=s.partition('\n');assert head.startswith('当前阶段：MAIN559北辰站内/导向候选')
s='当前阶段：北辰站内墙地/柜台与三块导向已通过MAIN562普通两档对照并更新桌面；Claude继续MAIN561北辰进近/泊位主项及两平台备用。长期目标第一阶段完成。\n'+tail
line='| 1 北辰站内 | 气闸—通廊—大厅墙地顶/补给窗口/柜台，备用三块现有短导向 | MAIN559主项/导向交齐，CPU与隔离原生通过；MAIN560普通实拍/发布进行中 |'
assert s.count(line)==1
s=s.replace(line,'| 1 北辰站内 | 气闸—通廊—大厅墙地顶/补给窗口/柜台，备用三块现有短导向 | MAIN562通过并发布；仅地坪私有参数校准，原灯光不动；远端暗通道作为原有照明限制保留 |',1)
md.atomic_write(p,md.crlf(s),expected=old)
prompt='''MAIN559 北辰站内 candidate-main-p0（f6f1f9ff）与导向 candidate-signs-p0（7f361847）已由 MAIN562 接入并更新桌面。请读 Docs/ArtContracts/ART-WORLD-09-outer-hub-interior-main562-review.json；原图与SHA在 Automation/Evidence/Station562/originals-for-claude.json。工程仅校准私有地坪Tint=4，没有改作者包。站内无需返修、重渲或重包。
请继续已派 MAIN561：先读 ART-WORLD-10-outer-hub-exterior-main561.json 与同名-prompt.txt。主项 outer_hub/002、003、004、005、006、009–011 共8实例6网格，做北辰补给臂—服务楼—主结构—货物储存区完整样段；保留轮廓和原实体包络，006使用现装Station434观察窗源且只改UV/材质，保留玻璃/灯面。最多一套2048 PBR、4私有MI、净增6000三角。备用007/008两平台只改UV/材质，零几何，优先复用主项/旧地坪，额外上限1024 BC/ORM与2MI。
新目录ART-WORLD-10-outer-hub-exterior-v1制作，不改已验站内、其它模块、航标、太阳灯光、碰撞、航路、玩法、存档或冻结包。最多主项两组、备用一组720p CPU前后图，每项最多两次有依据尝试；正常视距无收益就停止，不渲长片。交源/候选逐SHA、实例替换映射、槽表、回退和新增成本；三作者标记保持false，实机由工程验收。MAIN561范围不增加，也不重复MAIN559。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode())
print('MAIN562 published stage recorded; remaining art goal active and MAIN561 scope unchanged.')
