"""Record the completed P7 release; retain the failed P8 lighting evidence."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Materials480'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md

def ref(p):return dict(path=str(p),sha256=sha(p))
def replace_line(p,old,new):
 raw=p.read_bytes();a,b=md.crlf(old),md.crlf(new)
 assert raw.count(a)==1,p
 md.atomic_write(p,raw.replace(a,b,1),expected=raw)

build=read(E/'editor/build-status.json')
status=L/'Automation/Evidence/VerifyPlayEntry-20261112-123130-246-status.json'
entry=L/'Automation/Evidence/play-entry-final.json'
assert build['exitCode']==read(status)['exitCode']==0 and read(entry)['passed']
for n,h in build['binaries'].items():assert sha(L/n)==h
(E/'editor-entry-verification.json').write_bytes(entry.read_bytes())
write(E/'editor-installation.json',dict(task='MAIN480',version=480,installed=True,verified=True,
 module=ref(L/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'),
 build=str(E/'editor/build-status.json'),backup=read(L/'Automation/Evidence/runtime-candidate.json')['backup'],
 entryVerification=str(E/'editor-entry-verification.json'),entryVerificationStatus=str(status),sourceHashes=build['sourceHashes'],
 ordinaryClientSHA256=build['ordinaryClientSHA256'],personalSaveAccessed=False,
 verificationScope='Same-source module and default map loaded with NullRHI; not graphical editor Play.'))
accept=read(E/'normal-r1/acceptance-verified.json');desktop=read(E/'desktop-installation.json')
assert accept['passed'] and desktop['version']==480
assert accept['exeSHA256']==build['ordinaryClientSHA256']==sha(Path(desktop['executable']))
assets=read(E/'asset-install.json')
assert all(sha(L/n)==h for n,h in assets['files'].items())
assert sha(Path(assets['binding']['path']))==assets['binding']['afterSHA256']
cleanups=[read(E/f'cleanup-{r}.json') for r in ('normal','normal-r1')]
assert all(r['completed'] for r in cleanups)
cleaned=int(sum(r['bytes'] for r in cleanups))
review=dict(task='MAIN480',version=480,decision='P7 accepted and installed; P8 held for absent cabin lighting.',
 exterior=dict(package='candidate-p7-exterior-material',SHA256SUMS='e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9',
  installed=True,nativeReview=ref(L/'Automation/Evidence/Vessel471/native-r2/assets.json'),
  isolatedReview=ref(E/'exterior-visual-review.json'),ordinaryAcceptance=ref(E/'normal-r1/acceptance-verified.json'),
  visualReview=ref(E/'ordinary-visual-observations.json'),assetInstallation=ref(E/'asset-install.json'),
  geometryChanged=False,collisionChanged=False,sharedMaterialsChanged=False,additionalTextureMiB=10.67),
 interior=dict(package='candidate-p8-interior-material',installed=False,gpuVerified=False,
  visualReview=ref(E/'interior-visual-review.json'),reason='Both baseline and candidate aisle too dark. C03 has no cabin lights; no material defect confirmed.',
  next='P11 received during release; engineering lighting review under MAIN481.'),
 originalsForClaude=ref(E/'originals-for-claude.json'),isolatedOriginals=ref(E/'isolated-originals-for-claude.json'),
 desktop=ref(E/'desktop-installation.json'),editor=ref(E/'editor-installation.json'),
 sourceRevisions={r['path']:sha(L/r['path']) for r in read(E/'source-integration.json')['files']},
 limits=['Fixed same-client whole-ship views at real berth lighting, not manual piloting.',
 'Door-edge speckles are a nonblocking observation; P11 proposes a limited follow-up.',
 'P9 remains archive-only. P10 remains installed from MAIN479.'],
 authorPackageFlagsUnchanged=True,personalSaveAccessed=False,unityChanged=False,cleanupBytes=cleaned)
write(L/'Docs/ArtContracts/ART-SHIP-C03-materials-main480-review.json',review)
write(E/'review.json',review)
heading='## MAIN480 · 雪鸮材质实拍续验（Codex，2026-11-12）'
following='## MAIN479 · 雪鸮双尾焰普通客户端接入（Codex，2026-11-12）'
block=heading+f'''

P7 外观材质已发布 MAIN480 r1，普通 EXE {accept['exeSHA256'][:12]}…；桌面「逐光：边境航线」与同源编辑器同步。先复用原生几何/法线/UV/槽位验收，再完成隔离两档12张换前换后原图，以及普通客户端两档各2张前斜/后斜整船图，均逐张审阅。灰蓝首尾、浅灰冷藏段与深色动力区有明确收益，货门掉漆偏碎为非阻断观察。只新增11个私有资产并替换bindings中3条mesh path，其余几何/碰撞/机构/灯光/存档规则不变。原图和SHA：Materials480/originals-for-claude.json；回执：ART-SHIP-C03-materials-main480-review.json。

P8未安装：720p通道基线与候选均近黑，不能判断材质收益；三块屏面共享绑定保持。当前C03没有舱内灯布置，不通过调曝光或共享天光掩盖；不重复1080p黑图。P8原图和失败审阅保留。Claude已交P11灯位方案，转MAIN481隔离接入与校准；P9不导入，P10已发布，不重复旧货运/维修/航行测试。

保留三次工具问题证据：隔离首轮隐藏红隼机构在两帧间移动，r1只冻结并恢复静态采样的自有Tick；普通首轮两处审计C++编译错误已修；普通720p采集结束后解析器误要求无后继阶段的finalState，改为核对两张状态完全一致及实际资源/零替换，5个反例拒绝。复用完整720p回执与原图，不重拍；普通EXE未因采集器修正重编，按已有build-reuse规则绑定新工具计划。

程序白名单替换10文件，原快捷方式字节、目标与UserDir参数保持，个人存档未访问。编辑器默认地图NullRHI加载通过，不称图形Play。按计划清理两套已结束构建的重复备份3918文件、{cleaned}字节（约{cleaned/1048576:.2f}MiB），保留Vessel464同SHA副本、唯一回退、失败证据和热缓存。Unity及冻结作者包不动，分发包仍MAIN300。

给Claude：P7不重包，P8不改纹理。P11已收到，下一步按MAIN481制作薄型实体灯具，备用为P11已提出的门底/门槛最小掉漆调整；提示词已在聊天先给出，具体边界以MAIN481契约为准。N374-01仍随下一次实际UI-11交付。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 md.replace_section(p,heading,following,block)
p=L/'README.md';old=p.read_text('utf-8-sig').splitlines()[2];assert 'MAIN479' in old
replace_line(p,old,'当前入口与版本以 [实际入口](Docs/实际入口.md) 和 [当前版本](Docs/当前版本.md) 为准。桌面和编辑器已同步 MAIN480：雪鸮首版外观材质通过720p/1080p普通客户端整船实拍并安装，保留双尾焰、备用冷却保货与故障常规限速。P8舱内材质因缺照明暂不安装，P11灯位方案转下一轮隔离验收；P9不安装。[本轮回执](Docs/ArtContracts/ART-SHIP-C03-materials-main480-review.json)。下方为历史记录。')
p=L/'Docs/总体策划.md';old=next(s for s in p.read_text('utf-8-sig').splitlines() if s.startswith('**MAIN479当前状态'))
replace_line(p,old,'**MAIN480当前状态（2026-11-12）**：桌面与编辑器已发布MAIN480，雪鸮P7外观材质完成两档隔离对照与普通客户端整船实拍并安装，轮廓与玩法不变。P10双尾焰、MAIN474备用冷却与常规导航75%限速保留，已通过货运/维修/拒写与重进不重复。P8舱内候选因缺实际照明未安装，P11转MAIN481隔离校准，P9备用。固定船型制造和新船已有可玩入口，成本/工期仍为试用口径；跨星系经营尚未完成。下列为历史快照。')
md.replace_section(L/'Docs/美术资源与优化清单.md','MAIN479：P10','MAIN473：P9',
 'MAIN480：P7外观材质已通过原生、隔离及普通客户端两档实拍，桌面/编辑器更新MAIN480。P8因C03舱内无灯、通道近黑暂不安装，不改曝光凑通过；P11灯位方案已收到，MAIN481继续。P9仅备用，P10已发布。下一作者阶段为薄型实体灯具，备用为P7门底/门槛最小掉漆调整，按MAIN481边界执行；冻结包不动。\n\n')
print(dict(desktop=480,editor=480,cleanupBytes=cleaned))
