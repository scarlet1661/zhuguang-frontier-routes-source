"""Record completed CPU/build work and the explicit remaining ordinary-client gate."""
import json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Sun431'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
from Workflow.shared_markdown import replace_section

build=read(E/'normal/plan.json');editor=read(E/'editor/build-status.json');gate=read(E/'terminal-r1/gpu-gate.json')
assert build['hostRestored'] and not build['testOnly'] and editor['exitCode']==0 and editor['installedModuleUnchanged']
assert editor['ordinaryClientSHA256']==build['normalExecutableSHA']
cleanup=read(E/'cleanup.json')
toolpaths=['Tools/Workflow/acceptance.py','Tools/Sun431/replan.py','Tools/Sun431/editor.py','Tools/Sun431/cleanup.ps1','Tools/Sun431/record.py']
toolplan=plan.create(toolpaths,task='MAIN431-tools',scope_review='Capture-only immutable build reuse, ordinary editor incremental build, exact duplicate cleanup and recording; no second game release.')
assert not toolplan['gameBuildRequired']
write(E/'workflow-amendment-plan.json',toolplan)
policy=read(LAB/'Automation/Evidence/Review394/policy-tests.json');assert policy['passed'] and policy['tests']==23
write(E/'workflow-policy-tests.json',dict(policy,inputHashes=toolplan['inputs'],reuseChecks=str(E/'normal-r1/workflow-tests.json')))

p=read(E/'editor/installation-plan.json')
p['requiredReleaseAcceptance']=str(E/'normal-r1/acceptance-verified.json')
write(E/'editor/installation-plan-r1.json',p)

art=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/candidate-material-p1'
identity=read(E/'world05-material/identity.json');checks=read(E/'world05-material/author-check.json')
assert checks['passed']==checks['total']==6
bindings=read(art/'data/bindings.json')
for row in bindings['fbxIndex']:
    path=(art/row['fbx']) if row['fbx'].startswith('fbx/') else LAB.parent/row['fbx']
    assert sha(path)==row['sha256']
report=dict(task='MAIN431',package=str(art),sha256sums=identity['sha256sums'],files=identity['files'],
    cpuPackageVerified=True,authorChecksReproduced=True,reviewedImages=[dict(path=str(f),sha256=sha(f)) for f in sorted((art/'frames').glob('*.png'))],
    observation='CPU views show a clearer floor/wall/service split and three short signs. Dark floors, low sign contrast and repeated wall panels remain real-light observations, not confirmed engine defects.',
    authorBlockers=[],integrationStatus='CPU candidate only, not part of MAIN431 ordinary release',
    nextEngineering=['Three UV-changed meshes native import and source-buffer comparison','Private texture/material/sign-offset adaptation','Actual walk-height lighting/glass/legibility and service path'],
    limits=['CPU artist lights are not game lighting','WORLD04 industrial texture dependency is still a candidate','No new walking/service/native/GPU proof'],
    packageUnchanged=True,unrealVerified=False,gpuVerified=False,installed=False)
write(E/'world05-material/review.json',report)
write(LAB/'Docs/ArtContracts/ART-WORLD-05-material-main431-review.json',report)

review=dict(task='MAIN431',implemented=True,nativeSunVerified=True,ordinaryBuildComplete=True,editorBuildComplete=True,
    normalExecutableSHA256=build['normalExecutableSHA'],releaseEvidence=str(E/'normal-r1'),
    buildReuse='Original ordinary program and source/config/assets unchanged; immutable normal-r1 revises capture tools only.',
    gpuVerified=False,installed=False,desktopVersion=425,editorVersion=425,gpuGate=gate,
    activeBuildOrTestWorkers=[],cleanupBytes=cleanup['bytes'],personalSaveAccessed=False,unityChanged=False,authorFrozenPackagesChanged=False,
    next=['No player game and GPU <=15% for 20 seconds','Tools/Sun431/capture.py 720 then 1080: eight planned originals, regional handoff and recovery','Review current images, replan.py accept, planned_release check/install normal-r1','Install exact editor installation-plan-r1 and ordinary module, verify Play entry'],
    authorMaterialReview=str(E/'world05-material/review.json'))
write(E/'review.json',review)
statepath=LAB/'Automation/Evidence/Planet428/work-state.json';state=read(statepath)
state['currentWork']='MAIN431 ordinary client and editor module built. Capture harness corrected without recook; normal-r1 is the current acceptance evidence. Genshin running, so GPU/installation are pending. No active engineering test/build process.'
state['remaining']=['MAIN431 ordinary Shipping 720p/1080p regional cargo/recovery and current visual acceptance','Accepted ordinary release desktop/editor update']
state['currentContinuation'].update(ordinaryBuild='Automation/Evidence/Sun431/normal/plan.json',releaseEvidence='Automation/Evidence/Sun431/normal-r1',gpuGate=gate,
    next=review['next'],claude='MAIN430 material candidate observed and CPU reviewed (99f29bbf); no re-render/repack requested. Native/GPU pending.')
state['evidence']['sun431Review']='../Sun431/review.json';write(statepath,state)
entry=f'''## MAIN431 · 星系太阳方向与普通候选就绪（Codex，2026-11-10）

继续外缘矿带首区。现有太阳灯方向已接同一恒星位置、地点框架和船体姿态，亮度/颜色/资源保持，离开恢复原状态。完整地图NullRHI验证八地点及转向、自由观察/暂停、非法帧和退出恢复；旧方向偏差约87.90–125.87度，修正后达到0.0001度容差。相关原生证据已通过，未变的MAIN429区域启动/航路/跨进程及MAIN425玩法证据复用，不重跑经济维修。

普通MAIN431封包和同源编辑器增量构建已完成。EXE `{build['normalExecutableSHA']}`，包含已验50资产/105实例；行星实体候选和作者新材质未启用。编辑器仅增量两处源码，未覆盖现装。发现截图器未登记429/431且漏传外缘专用参数，已修；新证据 `Sun431/normal-r1` 原样复用本次EXE及32项程序身份，不重烘焙。原normal的冻结计划/构建回执保留，复用只允许精确capture工具变化，源码/配置/资源/检查集与截图预算变化会拒绝；轻量工具正反例及23项原门禁回归通过。截图仍每档4张，总8张。

当前游戏/GPU：原神PID70288，GPU38.181%，未启动图形测试。桌面与编辑器继续MAIN425，普通431尚未发布，分发版不变。下一步空闲后使用 `Tools/Sun431/capture.py 720 / 1080`，审阅同版原图，经normal-r1发布门禁后更新桌面和编辑器；编辑器安装清单为 `Sun431/editor/installation-plan-r1.json`。本轮无新游戏实拍，不用作者CPU图代替。

Claude北辰站内材质候选已发现：candidate-material-p1，清单99f29bbf59f46c183b8f2493d259d5f1aadd6706c512b0baf177b22bdbad6924，29文件。逐文件身份、6项作者只读复跑及16件FBX引用核对通过，6张CPU前后图已审。地面/墙面/服务色区分可见，暗部、标牌对比与墙缝重复留作真实灯光观察；未确定作者阻断，不要求调色重渲。3个UV变更件与4张新图尚待原生/材质/实际步行验收，未接入。WORLD04额外预览范围与包外复检的小说明已补齐；候选依赖仍非正式批准。回执 ART-WORLD-05-material-main431-review.json。

**给Claude：MAIN430已观察到候选，暂不重复出包、补渲或改几何。** 原包保持；完成已有交付身份/日志即可。工程先做原生适配和真实灯光，CPU暗部不能直接当工程缺陷派返修。三处短导向已在本包，不再另开小任务；下一完整制作阶段须先给范围。

按明确Plan/Apply清理4个已恢复宿主的重复回退文件，释放{int(cleanup['bytes']):,}字节（约{cleanup['bytes']/1024**2:.1f}MiB），完整同哈希回退、热缓存、普通候选、失败证据和原图保留。个人存档/Unity/冻结包未动；构建与测试已全部退出。总回执 Sun431/review.json。

'''
for path in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    replace_section(path, '## MAIN431 ', '## MAIN430 ', entry)
print('MAIN431 records updated; ordinary client and editor ready, GPU release still pending.')
