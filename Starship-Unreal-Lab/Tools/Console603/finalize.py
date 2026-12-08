"""Record the installed single-shell increment without closing the broader art goal."""
from prepare import L,E,read,write,sha,ref
from pathlib import Path
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md

O=E/'normal';assert read(O/'installed.json')['installed'] and read(E/'asset-installation.json')['installed']
previous=L/'Automation/Evidence/Controls602/desktop-installation.json';d=read(previous)
exe=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(d['executable']))==exe
assert all(sha(Path(x['path']))==x['sha256'] for x in d['links'])
write(E/'desktop-installation.json',dict(d,priorReceipt=str(previous),programReceipt=str(O/'installed.json'),version=603,executableSha256=exe))
p=L/'Docs/ArtContracts/ART-FUT-DETAIL-01-console-main603-review.json';r=read(p)
r.update(installed=True,installation=dict(assets=str(E/'asset-installation.json'),desktop=str(E/'desktop-installation.json')));write(p,r)
write(E/'progress.json',dict(task='MAIN603',status='installed-accepted',desktop=603,goalComplete=False,
    lastCompleted='One console shell and five private assets accepted in ordinary720/1080 and installed. Existing desktop shortcuts and personal-save arguments unchanged.',
    next='MAIN577 remaining visible cabin surfaces and lighting: identify a substantial unaccepted scope from current ordinary images before assigning more author work. Do not repeat console/displays/controls or old shadow205 variants.'))
block=f'''## MAIN603 · 主驾驶台材质与收边接入、桌面发布（Codex，2026-11-17）

DETAIL01 r3主台面part_00076（1114/732/112）及B图集通过普通720/1080两机位8张前后实拍，5个私有资产与桌面MAIN603（{exe[:8]}）已安装，MAIN602保留回退。左看时涂装外壳、嵌板收边和下缘可辨，中央低头收益较小；原舱壁硬影仍在，不称光照已解决。

原MAIN201/202几何与支承证据按SHA复用，本轮未重跑。首次重算切线出现LOD0/1的3/2个零切线顶点；进一步原始回读确认作者UV0各有1个零切线角点。只在工程FBX副本补这2个角点，采用其它作者法线/切线，其余节点、几何、UV和UV1基底不变；冻结包不改。重新导入/重开及普通客户端三LOD真实U/V基底通过，失败证据保留。五个资产中贴图和实例未重做。

MAIN600显示器、MAIN602操纵器、三块原嵌板、回台、八屏文字、轮廓、碰撞、光照和曝光保持。只验本轮新增风险，不宣称全角度、动态LOD或性能基准。

MAIN601冻结接入映射已验，P3无作者返修；P4仍是独立备用，旧AO接触带疑点D601-01保留，不为凑齐安装。Claude无需重包、重渲或修本轮工程切线副本。下一制作范围先由当前实拍定位，不重复派未变任务。

回执ART-FUT-DETAIL-01-console-main603-review.json；原图Console603/originals-for-claude.json；安装及回退见asset-installation.json、normal/installed.json、desktop-installation.json。快捷方式字节与旧UserDir参数保持，个人档未访问，Unity与冻结包不动；编辑器模块MAIN507、分发ZIP MAIN300不变。MAIN577整体目标保持进行中。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(path,'## MAIN603 ·','## MAIN602 ·',block)
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes()
anchor='P3操纵器16件已通过MAIN602原生/普通两档实拍并安装桌面602；'
assert raw.count(anchor.encode())==1
addition='主台面part_00076已通过MAIN603普通两档实拍并安装，左侧涂装壳体/收边有收益；中央变化较小，原舱壁硬影未解决。'
md.atomic_write(p,raw.replace(anchor.encode(),(addition+anchor).encode(),1),expected=raw)
p=L/'Automation/Evidence/Surface577/goal-blocked-audit.json';backup=E/'goal-checkpoint-before.json'
assert not backup.exists();backup.write_bytes(p.read_bytes());g=read(p)
g.update(previousCheckpoint=ref(backup),previousTurnClassification='Read-only plugin assessment; no game change.',
    currentTurnClassification='Progress: console603 tangent defect repaired in engineering copies, ordinary720/1080 eight images accepted, five private assets and desktop603 installed.',
    consecutiveBlockedTurns=0,blocker=None,next='Identify current normal-play cabin surface or lighting gap; do not recheck accepted console603/displays600/controls602 or repeat pre205 shadow experiments.')
g['requirements']['materialSeparation']='Controls602, displays600 and main console603 accepted/installed; P4 optional pads remain uninstalled.'
g['requirements']['ordinaryRelease']='Desktop603 verified with unchanged shortcut/save arguments; editor507 and distributedZIP300 unchanged.'
g['evidence'].append(ref(L/'Docs/ArtContracts/ART-FUT-DETAIL-01-console-main603-review.json'));write(p,g)
print('MAIN603 desktop executable/shortcut identity confirmed; current checkpoint updated.')
