"""Close the accepted controls increment; retain the full active art goal."""
from prepare import L,E,read,sha,write
from pathlib import Path
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
O=E/'normal';assert read(O/'installed.json')['installed'] and read(E/'asset-installation.json')['installed']
previous=L/'Automation/Evidence/Cockpit600/desktop-installation.json';d=read(previous)
exe=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(d['executable']))==exe
assert all(sha(Path(x['path']))==x['sha256'] for x in d['links'])
write(E/'desktop-installation.json',dict(d,priorReceipt=str(previous),programReceipt=str(O/'installed.json'),version=602,executableSha256=exe))
p=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-main602-review.json';r=read(p);r.update(installed=True,installation=dict(assets=str(E/'asset-installation.json'),desktop=str(E/'desktop-installation.json')));write(p,r)
write(E/'progress.json',dict(task='MAIN602',status='installed-accepted',desktop=602,goalComplete=False,next='Receive frozen MAIN601 when delivered; P4 three inserts remain independent backup with display-foot AO concern. Do not repeat accepted P3 or require author rework.'))
block=f'''## MAIN602 · 驾驶舱操纵器复用验收与桌面发布（Codex，2026-11-17）

冻结DETAIL02 P3操纵器/油门/按键16件（f0433b3e）完成原生导入重开和普通720/1080三机位12张对照，20个私有资产及桌面MAIN602（{exe[:8]}）已安装，原MAIN600保留回退。右侧橡胶握持区/折层护套/金属夹板与按键、左侧油门握持带/金属杆/导轨分层明确；中央条边缘收益较小。屏字、台面、已装显示器、三隐藏护套环和碰撞保持。

48个冻结FBX与MAIN204/206原几何证据按SHA复用，64组原生源/三LOD回读及48组三LOD实际渲染U/V切线通过。本轮只验新增风险；原MAIN206距离换档失败不改为通过，不宣称动态LOD/完整帧时或新操纵器玩法。载入通知自然消失不计美术收益。

MAIN601还在building，未当作作者冻结交付。工程直接查拥有数据的源码和运行组件，16件无额外机构绑定；新显示器包围盒最近18.085cm，超过旧AO的15cm范围。P4原顶面/承托沿旧证明保持，两档未见明显烘焙残影；P3可独立接入，P4三块嵌板保持原件。未重烘焙、重建或修改作者包。

回执ART-FUT-DETAIL-02-controls-main602-review.json；原图Controls602/originals-for-claude.json，绑定与AO依据current-context.json，资产/桌面回退同目录asset-installation.json、normal/installed.json、desktop-installation.json。快捷方式字节和旧UserDir参数保持，个人档未访问，Unity/冻结包不动；编辑器模块仍MAIN507、分发ZIP仍MAIN300。MAIN577整体目标继续；Claude原MAIN601主备不变，不重复派工。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(path,'## MAIN602 ·','## MAIN601 ·',block)
path=L/'Docs/美术资源与优化清单.md';raw=path.read_bytes()
old='MAIN601主项复用P3操纵器16件，备用P4嵌板3件，只补当前接入差异，保护已装显示器/屏字/台面。'
new='P3操纵器16件已通过MAIN602原生/普通两档实拍并安装桌面602；橡胶/金属/按键分层可辨，不重做。MAIN601作者接入映射仍待冻结；P4三块嵌板独立备用，注意新显示器底脚与旧AO的关系，保护已装显示器/屏字/台面。'
assert raw.count(old.encode())==1;md.atomic_write(path,raw.replace(old.encode(),new.encode(),1),expected=raw)
p=L/'Automation/Evidence/Surface577/goal-blocked-audit.json';backup=E/'goal-checkpoint-before.json';assert not backup.exists();backup.write_bytes(p.read_bytes());g=read(p)
g.update(previousCheckpoint=dict(path=str(backup),sha256=sha(backup)),previousTurnClassification='Progress: MAIN60216 controls imported/reopened and ordinary720 passed; plugin discussion was read-only, not an art increment.',currentTurnClassification='Progress: ordinary1080 inspected, current binding/AO review completed,20 private assets and desktop602 installed.',consecutiveBlockedTurns=0,blocker=None,next='Receive MAIN601 frozen map; P4 optional pads remain next independent scope, not required for accepted P3.')
g['requirements']['materialSeparation']='Accepted cockpit controls602 now distinguish rubber, coated faces and metal; existing displays600 and workbay/tools retained. P4 pad material optional and not accepted.'
g['requirements']['ordinaryRelease']='Desktop602 verified; editor507 and distributedZIP300 unchanged.'
g['evidence'].append(dict(path=str(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-main602-review.json'),sha256=sha(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-main602-review.json')));write(p,g)
print('MAIN602 desktop executable and unchanged shortcuts verified; records updated, full goal active.')
