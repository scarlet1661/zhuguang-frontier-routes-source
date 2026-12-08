"""Close this accepted visual increment without closing the whole art goal."""
from prepare import L,E,read,sha,write
from pathlib import Path
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
O=E/'normal-r2';i=read(O/'installed.json');a=read(E/'asset-installation.json')
assert i['installed'] and a['installed']
previous=L/'Automation/Evidence/ServiceTools598/desktop-installation.json';d=read(previous)
exe=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(d['executable']))==exe
assert all(sha(Path(x['path']))==x['sha256'] for x in d['links'])
write(E/'desktop-installation.json',dict(d,priorReceipt=str(previous),programReceipt=str(O/'installed.json'),version=600,executableSha256=exe))
p=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-main600-review.json';q=read(p);q['installed']=True;q['installation']=dict(assets=str(E/'asset-installation.json'),desktop=str(E/'desktop-installation.json'));write(p,q)
write(E/'progress.json',dict(task='MAIN600',status='installed-accepted',desktop=600,goalComplete=False,next='MAIN601 existing P3 controls main and P4 inserts backup; author reuse delta map only.'))
block=f'''## MAIN600 · 驾驶舱中央与左显示器复用验收、桌面发布（Codex，2026-11-17）

MAIN599 integration-main599（7c0073fb，5文件）接入清单已验，无作者返修。DETAIL02 P1/P2共18件、22私有资产通过原生导入重开和普通720/1080三机位12图，桌面MAIN600（{exe[:8]}）已安装，旧MAIN598保留回退。正常驾驶、低头、左看时深色边框、金属把手与薄遮光罩有明确层次，较原同色厚壳减轻塑料感；屏字、显示矩形、窗外视线和台面保持。

原18件身份与变换、54FBX及MAIN203/206几何/屏幕采样按SHA复用；72组新旧原生回读和54组三LOD实际渲染U/V切线通过。只用P2完整2K三图，左半与P1逐像素相同。MAIN599确认ConsoleBridge r3未安装，C′窗柱在AO截止距离附近的微小差异无可见阻断；所审图未见新增明显串色或AO黑边。载入通知自然消失不计收益。

本轮只验静态代表机位，不宣称动态LOD往返或性能基准；MAIN206原4m/8m距离失败仍保留。原屏面0.85cm偏移及把手支柱间隙不重开。首次编译观察器函数重名已在r2修正，失败证据保留；安装脚本对r2证据路径的修正另存install_assets_r2.py，冻结构建输入不变。

回执ART-FUT-DETAIL-02-cockpit-main600-review.json，原图Cockpit600/originals-for-claude.json，安装与回退见normal-r2/installed.json及desktop-installation.json。快捷方式字节与旧UserDir参数保持，个人档未访问，Unity/冻结包不动；编辑器模块仍MAIN507、分发ZIP仍MAIN300。MAIN577长期目标继续；下一作者主备为MAIN601旧操纵器/嵌板接入差异清单，不重建重渲。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(path,'## MAIN600 ·','## MAIN599 ·',block)
path=L/'Docs/美术资源与优化清单.md';raw=path.read_bytes()
old='MAIN599作者整理DETAIL02中央/左侧显示器既有候选的18件接入清单，不重建或渲染。'
new='MAIN599清单已验，中央/左侧18件显示器通过MAIN600两档普通实拍并安装桌面600；不重做。MAIN601主项复用P3操纵器16件，备用P4嵌板3件，只补当前接入差异，保护已装显示器/屏字/台面。'
assert raw.count(old.encode())==1;md.atomic_write(path,raw.replace(old.encode(),new.encode(),1),expected=raw)
p=L/'Automation/Evidence/Surface577/goal-blocked-audit.json';backup=E/'goal-checkpoint-before.json';assert not backup.exists();backup.write_bytes(p.read_bytes());g=read(p)
g.update(previousCheckpoint=dict(path=str(backup),sha256=sha(backup)),previousTurnClassification=g['currentTurnClassification'],currentTurnClassification='MAIN599 map accepted; MAIN600 centre9 and left9 cockpit shells native and normal720/1080 accepted; desktop600 installed. MAIN601 P3/P4 reuse delta maps assigned.',consecutiveBlockedTurns=0,blocker=None,next='MAIN601 controls16 / inserts3 reuse delta maps; no repeat of accepted shells, stopped coldchain, wheels or lights.')
g['requirements']['materialSeparation']='Accepted workbay and tools598 retained; cockpit display shells600 installed. Existing controls/inserts remain original and are next reuse scope.'
g['requirements']['ordinaryRelease']='Desktop600 verified; editor module507 and distributed ZIP300 unchanged.'
g['evidence'].append(dict(path=str(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-main600-review.json'),sha256=sha(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-main600-review.json')));write(p,g)
print('MAIN600 desktop identity and links verified; records updated, whole goal remains active.')
