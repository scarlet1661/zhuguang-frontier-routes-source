"""Record the installed desktop and current whole-goal checkpoint honestly."""
from prepare import L,E,read,sha,write
from pathlib import Path
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
O=E/'normal';i=read(O/'installed.json');a=read(E/'asset-installation.json')
assert i['installed'] and a['installed'];previous=L/'Automation/Evidence/Workbay594/desktop-installation.json';d=read(previous)
exe=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(d['executable']))==exe
assert all(sha(Path(x['path']))==x['sha256'] for x in d['links'])
write(E/'desktop-installation.json',dict(d,priorReceipt=str(previous),programReceipt=str(O/'installed.json'),version=598,executableSha256=exe))
p=L/'Docs/ArtContracts/ART-K01-03-service-tools-main598-review.json';q=read(p);q['installed']=True;q['installation']=dict(assets=str(E/'asset-installation.json'),desktop=str(E/'desktop-installation.json'));write(p,q)
write(E/'progress.json',dict(task='MAIN598',status='installed-accepted',desktop=598,goalComplete=False,next='MAIN599 frozen cockpit P1/P2 reuse mapping; do not repeat accepted tools or stopped wheel/lighting.'))
block=f'''## MAIN598 · 四把维修工具验收与桌面发布（Codex，2026-11-17）

MAIN595 candidate-p0（63ae9329，69文件）已通过原生与普通720/1080两站位8图，12件工具/15私有资产及桌面MAIN598（{exe[:8]}）已安装。叉头平面与倒边、杆身凹槽、尾环棱面在正常视距可辨，圆管拼接感减轻。三LOD总4064/2240/960，较原5760下降；2张1024和1私有MI，无新法线图。游戏比CPU预览暗但结构仍可读，不改灯光曝光补亮。

本轮只验新风险：冻结身份/现装绑定/36FBX原实体包容/夹具0.45cm关系、48组新旧原生回读重开、实际12组件与36组三LOD渲染U/V切线、相机/曝光/其它资产/会话保持。不是动态换档/完整性能或新工具玩法验收。屏面文字、夹具、已验柜泵板框、手轮与碰撞保持；载入通知自然消失不计收益。手轮备用无收益停止，不安装，不要求作者返修重渲重包。

回执ART-K01-03-service-tools-main598-review.json；原图ServiceTools598/originals-for-claude.json；安装与回退同目录desktop-installation.json、normal/installed.json、asset-installation.json。快捷方式字节和原UserDir参数保持，个人档未访问，Unity/冻结包不动；原MAIN594保留回退。编辑器模块仍MAIN507、分发ZIP仍MAIN300，不冒称同步。下一作者主备见MAIN599；MAIN577长期目标继续。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(path,'## MAIN598 ·','## MAIN597 ·',block)
path=L/'Docs/美术资源与优化清单.md';raw=path.read_bytes()
old='MAIN595四把工具与手轮材料继续原主备，尚无冻结交付。'
new='MAIN595四把工具63ae9329已通过MAIN598原生/普通两档并安装桌面598，12件宽面/凹槽减少圆管感；手轮备用无收益停止，不安装。MAIN597四盏工作灯镜面对照无明确收益停止，正式灯光不改。MAIN599作者整理DETAIL02中央/左侧显示器既有候选的18件接入清单，不重建或渲染。'
assert raw.count(old.encode())==1;md.atomic_write(path,raw.replace(old.encode(),new.encode(),1),expected=raw)
# Replace the stale MAIN578-only checkpoint, retaining the historical record.
p=L/'Automation/Evidence/Surface577/goal-blocked-audit.json';backup=E/'goal-checkpoint-before.json';assert not backup.exists();backup.write_bytes(p.read_bytes())
refs=[]
for n in ('ART-WORLD-14-rock-material-main578-review.json','ART-WORLD-13-rockc-main582-review.json','ART-WORLD-13-rockmain-main584-review.json','ART-K01-03-service-tools-main598-review.json'):
    x=L/'Docs/ArtContracts'/n;refs.append(dict(path=str(x),sha256=sha(x)))
write(p,dict(task='MAIN577',goalComplete=False,status='active-progress',previousCheckpoint=dict(path=str(backup),sha256=sha(backup)),previousTurnClassification='MAIN596 P4 rejected after normal720; exact stage changes restored; desktop594 retained',currentTurnClassification='MAIN597 no-benefit lighting diagnosis stopped honestly; MAIN595 tools independently accepted and desktop598 installed; MAIN599 frozen cockpit reuse stage assigned',consecutiveBlockedTurns=0,blocker=None,evidence=refs,requirements=dict(rockShapeAndTexture='MAIN578 mother rock, MAIN582 RockC, MAIN584 RockMain accepted/installed; environmental mapping586 rejected',hullHardSurfaces='Accepted local upper panel/stern/hood; stopped nose/drive scopes not reopened',materialSeparation='Workbay589/591/592/594 and tools598 installed; no whole-ship quality completion claim',connectionsAndScale='Accepted equipment/pad supports retained; tool clip relationships unchanged',lightingAndReflections='Prior light/glass variants and MAIN597 stopped without clear benefit; no formal lighting change',ordinaryRelease='Desktop598 verified; editor module507 and distributed ZIP300 unchanged'),next='MAIN599 central9 and left9 display-shell existing candidate reuse map, then native/normal-view benefit checks',personalSaveAccessed=False))
print('MAIN598 desktop installed; links/profile arguments unchanged. Goal checkpoint updated, MAIN599 ready.')
