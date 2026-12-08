"""Finalize the tested presentation driver; no user saves or art changes."""
from pathlib import Path
import importlib,json,datetime,shutil
V=importlib.import_module('Verify-EngineerCharacter216');V.guard()
L=V.LAB;E=L/'Automation/Evidence';O=E/'EngineerPresentation-20261028';run=O/'20261028-191142-765fa717'
assert not (O/'review.json').exists()
state=V.read(run/'status.json');assert state['passed'] and state['productionUnchanged'] and state['pid'] is None
reports=[]
for p in run.glob('*verification.json'):
    r=V.read(p);assert r['passed'],p.name
    reports.append(dict(name=p.name,checks=len(r['checks'])))
runtime=V.read(run/'engineer-runtime-verification.json')
before=V.read(run/'production-before.json');after=V.snapshot()
assetkeys=[p for p in before if p.startswith(('Content/','Config/'))]
assert all(V.sha(L/p)==before[p] for p in assetkeys)
host=Path(state['host']);plugin='Plugins/WayfarerRuntime/'
sourcekeys=[p for p in before if p.startswith(plugin+'Source/')]
assert all(V.sha(L/p)==before[p]==V.sha(host/p) for p in sourcekeys)
module=V.read(run/'module-identity.json');installed=V.read(E/'runtime-candidate.json')
dll=L/(plugin+'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll')
assert V.sha(dll)==module['sha256']==installed['dllHash'].lower()
assert installed['buildStatus'].endswith('20261028-191142-765fa717/build-status.json')
assets=V.read(run/'isolated-art-inputs.json')['assets']
assert all(V.sha(host/p)==sha for p,sha in assets.items())
gait=V.read(E/'EngineerGait-20261028/review.json');assert V.sha(Path(gait['executable']))==gait['executableSha256']
cleanup=V.read(E/'Cleanup-20261028-191528-723/result.json');assert cleanup['state']=='completed'
assert not (V.ART.parent/'staging-p1-r3').exists(),'New art arrived; review before closing'
installation=dict(installed,cpuVerified=True,testedModuleSha256=module['sha256'],evidence=str(run),formalArtInstalled=False)
V.write(O/'installation.json',installation)
review=dict(task='MAIN217',completedAt=datetime.datetime.now().astimezone().isoformat(),passed=True,
    implemented=['Actual swept distance drives idle/walk/wait and 47.89cm/s matching playback rate',
      'Pause/interface/save rejection/read-only/invalid step freeze transient pose without catchup',
      'Explicit validated mesh/three clip binding, no collision/physics/animation-driven gameplay',
      'SingleNode native pose sampling with notifications disabled, no independent component ticking',
      'Visual reattachment after synthetic reload does not duplicate crew or consume resources'],
    cpu=dict(checks=sum(r['checks'] for r in reports),reports=reports,engineerChecks=len(runtime['checks']),
      movingFrames=runtime['movingPoseFrames'],waitingFrames=runtime['waitingPoseFrames'],visualBinds=runtime['visualBinds'],
      actualSampledFootTravelCm=runtime['nativeFootTravelCm'],closedDoorSeconds=runtime['closedDoorTraversalSeconds'],
      repairSimulationSecondsIncludingReloadAndTwoSecondAuthorizationWait=runtime['repairSimulationSecondsIncludingReload'],
      scope='NullRHI actual map collisions, native skeletal component, synthetic full hire/departure/fault/permission/repair/reload chain; accelerated simulation'),
    firstFailure=dict(evidence=str(O/'20261028-190502-92f8270d'),cause='SingleNode mode omitted: SetAnimation/SetPosition did not sample; no actual stationary wait in first fixture',preserved=True),
    installed=dict(moduleSha256=module['sha256'],backup=installed['backup'],productionAssetsConfigUnchanged=len(assetkeys),sourceFilesMatchedCompiled=len(sourcekeys),formalArtInstalled=False),
    desktop=dict(version='MAIN215',changed=False,reason='Formal model r3 pending E216-01, no new GPU acceptance or release this round'),
    gpuVerified=False,personalSaveAccessed=False,unityUntouched=True,claudeFrozenUnchanged=True,
    cleanup=dict(bytesRemoved=cleanup['bytesRemoved'],logicalGiB=round(cleanup['bytesRemoved']/2**30,3),receipt=str(E/'Cleanup-20261028-191528-723/result.json')),
    pending=['Claude r3 E216-01 back weights','Formal character installation and moving foot-slip/transition/doorway/repair visual acceptance','Hand/device contact targets and contact actions remain deferred','Non-Shipping VSM warning remains separate unresolved work'])
V.write(O/'review.json',review)
counts=review['cpu']['checks'];gib=review['cleanup']['logicalGiB']
p=L/'Docs/ArtRequests.md';text=p.read_text('utf-8-sig');mark='## MAIN216：'
pos=text.index(mark)
entry='''## MAIN217：动画驱动已接好，作者仍只修 E216-01（2026-10-28）

Codex已接实际位移驱动idle/walk/wait、暂停/保存失败冻结及读档重建；独立NullRHI使用r2原生骨骼组件走完通行/材料等待/维修链。组件SingleNode模式遗漏已由Codex修复，不是作者问题。正式模型未安装，动态脚滑/画面切换仍待r3验收；不要求作者新增动作、改速度或重复单位返修。维修手部接触目标尚未冻结，继续不做。

**可直接发Claude**：请按下方MAIN216的E216-01继续完成背部权重定向返修，未交齐就完成现有工作，不另开新任务。只修三LOD局部躯干权重和必要生成逻辑，保留已通过的厘米/root、22骨、造型/拓扑/UV/贴图、三段原动作及47.89cm/s步速；30cm径向和42cm站姿深度保持。先交新的staging-p1-r3，包含可编辑源、受影响FBX、同机位背面/斜后CPU对照、逐帧包络/权重/脚滑报告、完整FILELIST/SHA256SUMS和限制。未变文件逐字节复用，旧包冻结，不重复整套渲染；未做Unreal/GPU就标false。代码动画驱动由Codex完成，不做手指骨、手部插槽或维修接触动作。不覆盖Unreal、Unity、存档或冻结资源，持续记录日志，结束只清理可再生缓存。

'''
p.write_text(text[:pos]+entry+text[pos:],encoding='utf-8')
p=L/'README.md';text=p.read_text('utf-8-sig');pos=text.index('\n\n')+2
entry=f'''**MAIN217 轮机员动画驱动已更新工程（2026-10-28）**：行走按真实位移匹配步速，受阻/材料等待时停步，暂停/菜单/保存失败冻结姿态，读档后重建单一角色。{counts}项CPU检查通过，隔离原生骨骼实际取样覆盖977个移动帧、20个等待帧和3次绑定；含中途读档及2秒材料授权等待的维修模拟94.4秒。修复了接入时未开启SingleNode导致留在绑定姿势的问题。**正式角色仍未安装，当前画面仍是占位；r3背部返修和移动脚滑/画面过渡待验。** 桌面保持MAIN215，个人档/Unity/Claude源不动；本轮未用GPU，清理{gib:.3f}GiB缓存。[验收与代码回退](Automation/Evidence/EngineerPresentation-20261028/review.json) · [Claude当前任务](Docs/ArtRequests.md)。

'''
p.write_text(text[:pos]+entry+text[pos:],encoding='utf-8')
p=L.parent/'Starship-Interior/docs/并行开发.md';text=p.read_text('utf-8-sig')
heading='## MAIN-217：轮机员表现驱动与暂停恢复（2026-10-28，进行中）';assert text.count(heading)==1
text=text.replace(heading,'## MAIN-217：轮机员表现驱动已接入开发工程（2026-10-28）',1)
heading='## MAIN-217：轮机员表现驱动已接入开发工程（2026-10-28）';pos=text.index(heading)+len(heading)
entry=f'''

**完成代码安装，正式角色仍未装。** 第二轮{counts}项CPU/NullRHI全部通过，角色专项47项：977个真实移动帧驱动walk/比例播放、20个材料授权等待帧原地wait、原生脚骨行程21.1915cm证明确在采样而非绑定姿势；暂停/菜单/保存拒绝/只读/非法dt冻结且恢复无追赶，缺动作拒绝替换当前显示，视觉不改32/89cm胶囊。实际通行、诊断→隔离→到备件位等待→明确授权→取件→更换→复测和中途读档通过，门6.9秒、总维修94.4模拟秒（含2秒等待），三次重建/单实体、材料一次消费保持。原步速47.8900cm/s。使用r2只是固定隔离驱动验证，不批准其背部外观，也不等同于GPU移动脚滑/正常手感/维修接触动作通过。

编辑器关闭后按源/引擎版本核对安装DLL SHA `{module['sha256']}`，回退 `{installed['backup']}`；{len(assetkeys)}个生产Content/Config哈希、{len(sourcekeys)}个当前源码与受测副本一致，r2冻结包40条SHA保持。正式Content无Engineer216导入，桌面仍MAIN215，个人档未访问，Unity/Claude源未写。本轮未启动GPU、OS输入/窗口或UAC。头骨原生尺寸保持；首轮真实接入失败和未覆盖等待场景的报告、源码已留存，第二轮同宿主增量编译8.54秒，不重复建环境。

截至收尾仍无staging-p1-r3；作者继续原E216-01局部权重返修，ArtRequests已先给可转发提示词，无新增美术细节任务。剩余GPU画面/移动脚滑/门口和维修表现待r3通过后安排，hand_r接触目标/动作不提前制作。清理已结束宿主3处再生缓存{cleanup['bytesRemoved']:,}字节（{gib:.3f}GiB），保留原生输入、源码、模块、合成档、首轮失败/第二轮通过证据及回退。总证据EngineerPresentation-20261028/review.json，最终run 20261028-191142-765fa717；HEAD cb2083a及原26项未提交工作保持，Codex未提交，全部自有验证已结束。下方保留过程记录。
'''
p.write_text(text[:pos]+entry+text[pos:],encoding='utf-8')
V.guard()
print(json.dumps(dict(cpuChecks=counts,dllSha256=module['sha256'],gpu=False,desktop='MAIN215',cleanupGiB=gib),ensure_ascii=False))
