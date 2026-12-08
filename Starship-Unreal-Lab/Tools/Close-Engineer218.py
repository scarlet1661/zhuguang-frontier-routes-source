"""Record bounded r3 CPU/native acceptance, pending GPU, protected final hashes."""
from pathlib import Path
import importlib,datetime,json
V=importlib.import_module('Verify-Engineer218');V.guard();O=V.O;L=V.L
assert not (O/'review.json').exists()
before=V.read(O/'protected-before.json');after=V.V.snapshot();assert before==after
e=Path(V.read(O/'native-run.json')['evidence']);status=V.read(e/'status.json');assert status['passed'] and status['productionUnchanged'] and status['pid'] is None
files=[O/'cpu-review.json',O/'scope-review.json',e/'import-result.json',e/'reload-result.json',O/'skin-review.json',O/'deformation-review.json']
reports=[V.read(p) for p in files];assert all(r['passed'] for r in reports)
warnings=V.read(O/'warning-review.json');assert warnings['passed'] and not warnings['added']
assert V.read(O/'source-corroboration.json')['passed'] and V.read(e/'inherited-check.json')['passed']
assets=V.read(e/'assets.json');inherited=V.read(e/'inherited-assets.json');assert set(assets)==set(inherited)
changes=[p for p in assets if assets[p]!=inherited[p]]
assert sorted(changes)==[f'Content/Engineer216/Meshes/SK_Engineer_LOD{i}.uasset' for i in range(3)]
gate=V.read(O/'gpu-preflight.json');assert gate['state']=='deferred-high-load' and gate['noClientLaunched']
cleanup=V.read(O/'cleanup-result.json');assert cleanup['protectedUnchanged'] and cleanup['remainingTargets']==0
desktop=L/'Builds/Unreal-Candidate-20261028-162147-0e9126ed/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
assert V.sha(desktop)=='9ad045bc4fc0f0bb99501a9928e8219f340663e07126ac81b28bd11fcdad9065'
counts=sum(len(r['checks']) for r in reports);back=V.read(O/'back-probe.json')['measurements']
source=V.read(O/'back-source.json');error=max(p['nativePoseErrorCm'] for r in source['measurements'] for p in r['points'])
pending=['Actual Unreal rear/rear-oblique cycles for idle/walk/wait on all three LODs, especially idle frame27 and wait armpit fold/front stripe','Automatic LOD 0→1→2→1→0 consistency','Full moving character foot-slip, yielding and repair presentation with MAIN217 driver before formal integration']
result=dict(task='MAIN218',completedAt=datetime.datetime.now().astimezone().isoformat(),verdict='CPU and native import passed; no new art revision requested; final visual approval pending GPU',sourceManifest=V.HASH,hashEntries=53,filelistEntries=52,totalFiles=54,cpuPassed=True,checks=counts,reportCounts=[dict(file=str(p.relative_to(O)),checks=len(r['checks'])) for p,r in zip(files,reports)],changedControlVertices=[434,366,102],frozenR1R2Unchanged=True,animationsTexturesUnchanged=True,backProbe=back,sourceNativeMaxErrorCm=error,unrealImportPassed=True,existingSkeletonAndAnimationsReused=True,bones=22,topBone='root',extraArmatureBone=False,changedNativeAssets=changes,bindingWarnings={'none':False,'sameImporterR2ControlPassed':True,'added':[],'details':'r3 reimport uses Interchange; same r2 control produces identical zero-time rebind and LOD naming warnings. Original r2 fresh legacy FBX warnings retain their original log.'},gpuVerified=False,gpuGate=gate,visualEvidence={'authorCpuImagesReviewed':['previews/engineer_r3_back_before_after.png','previews/engineer_r3_lod_front_check.png'],'finding':'Visible long back spikes and arched reflective stripe removed in supplied CPU comparisons; no new issue identified there. Not Unreal/GPU evidence.'},installed=False,desktopUpdated=False,desktopVersion='MAIN215',productionVersion='MAIN217',productionProtectedFiles=len(after),productionUnchanged=True,personalSaveAccessed=False,unityUntouched=True,cleanup=cleanup,pending=pending,backgroundTaskRunning=False)
V.write(O/'review.json',result);V.write(O/'protected-after.json',after)
prompt='请先读 Starship-Unreal-Lab/Docs/ArtRequests.md 顶部 MAIN218。staging-p1-r3 的 E216-01 权重返修已通过 Codex CPU 和 Unreal 导入复核，目前没有明确返修项，请冻结原包等待 GPU 验收，不出 r4、不重复渲染、不为原有绑定警告改骨架或动作。47.89cm/s、30cm径向、42cm站姿深度和原22骨保持；不做手指骨、hand_r插槽或维修接触动作。持续记录真实状态，不覆盖 Unreal、Unity、存档或冻结资源。'
entry=f'''## MAIN218：r3 权重与原生导入通过，GPU 待验（2026-10-28）

**当前没有新的作者返修项，保持 staging-p1-r3 冻结。** 清单8623baf2…c5364的53条哈希/52项FILELIST/54文件核验一致，p1/r2完整冻结复核。独立FBX差异只含三档躯干434/366/102个控制点权重；几何、法线、拓扑、UV、骨骼/绑定及原三动画/三贴图保持。新旧源之外不引用在制文件。

定向{counts}项CPU/原生检查通过：问题边idle第27帧LOD0/1为4.5723cm（原12.3603，绑定4.5518），LOD2为9.1378cm（绑定9.1716）；三动画全周期背部边拉伸约0.975–1.025，靴子变形与r2相同，包络不扩大。Blender源只读9循环和背部两点独立复核，源/原生压缩位置误差最大{error:.5f}cm。原生最大径向29.6956cm、walk深度54.0691cm保持，wait深度约34.52–34.58cm；原速47.89cm/s继续采用，42cm仅站姿。

隔离克隆原r2资产后只替换三LOD，387项导入/381项第二进程重开通过。仍22骨、root顶骨/单位变换、无额外Armature；原Skeleton、三压缩动画、纹理/材质9个资产逐字节保持，只有三网格.uasset变更、无新增资产。**绑定警告没有清零**：替换已有网格会走Interchange；同路径r2对照与r3的零时重绑、LOD命名提示完全相同，无新增警告，不要求作者为消警重新改骨架。保留原r2首次FBX导入和本次重导日志，不能混作同一次调用。

两张作者CPU对照已阅：背部尖折/拱起反光条已消除，未发现需要立即重改的点；仍不能代替GPU。当前连续30秒GPU约12–26%，未连续20秒低于15%门槛，无玩家匹配进程，未启动图形客户端。待验三档三动作背面/斜后全周期、idle27、wait腋窝及正面条、自动LOD进退；MAIN217移动脚滑/门口/维修表现也未冒称通过。正式模型未装，开发代码MAIN217、桌面MAIN215保持；个人档未访问、Unity/Claude源不动。

**可直接发Claude**：{prompt}

证据：[复核报告](../Automation/Evidence/EngineerCharacterR3-20261028/review.json) · [绑定警告同条件对照](../Automation/Evidence/EngineerCharacterR3-20261028/warning-review.json) · [GPU待验依据](../Automation/Evidence/EngineerCharacterR3-20261028/gpu-preflight.json)。

'''
p=L/'Docs/ArtRequests.md';s=p.read_text('utf-8-sig');pos=s.index('\n\n')+2;p.write_text(s[:pos]+entry+s[pos:],encoding='utf-8')
p=L/'README.md';s=p.read_text('utf-8-sig');pos=s.index('\n\n')+2
entry='''**MAIN218 轮机员r3：CPU/Unreal导入复核通过，GPU待验（2026-10-28）**。三档背部权重返修有效，原Skeleton/三动画复用且22骨/root保持，同导入路径未新增警告。GPU连续采样未满足空闲门槛，背面/袖窿和动态LOD实机验收未运行；**正式角色仍未安装**。开发代码MAIN217、桌面MAIN215保持。待空闲补三档三动画全周期背面/斜后、idle27、wait腋窝/正面条、自动LOD 0→1→2→1→0，再验移动脚滑/门口/维修表现。未启动任何后台待跑图形任务。[本轮结果](Automation/Evidence/EngineerCharacterR3-20261028/review.json) · [Claude冻结提示](Docs/ArtRequests.md)。

'''
p.write_text(s[:pos]+entry+s[pos:],encoding='utf-8')
p=L.parent/'Starship-Interior/docs/并行开发.md';s=p.read_text('utf-8-sig');heading='## MAIN-218：轮机员 r3 背部权重定向复核（2026-10-28，进行中）';assert s.count(heading)==1
new='## MAIN-218：轮机员 r3 CPU/原生通过，GPU 待验（2026-10-28）';s=s.replace(heading,new,1);pos=s.index(new)+len(new)
entry=f'''

**本轮CPU与原生通过，当前无新增美术返修；保留候选冻结，不安装。** 53条/52FILELIST/54文件及p1/r2逐哈希保持。基础113、范围39、原生导入387/重开381、压缩蒙皮28、全周期背部/靴/包络30，共{counts}项通过；另Blender9源循环和idle27同坐标复核通过。434/366/102权重顶点改变，几何/拓扑/UV/法线/骨骼绑定保持；三动画/三贴图字节一致。问题边12.3603→4.5723cm，LOD2为9.1378cm，全周期背部拉伸约±2.5%，源/原生误差≤{error:.5f}cm。42cm站姿、30cm径向、54.07cm行走及47.89cm/s不变。

沿用r2已导入Skeleton/压缩动画，克隆宿主中只三网格变更，9个继承资产字节保持，无新增骨架或物理资产；22/root/单位矩阵保持。替换已有网格走Interchange，零时重绑及LOD命名提示与同条件r2控制完全一致，不把旧首次legacy FBX日志与重导混淆；警告非零但无新类别，不派无意义消警返修。作者两张CPU图已阅，背部尖折/反光条改善可见，未冒充GPU。

GPU30秒采样12–26%未连续20秒≤15%，本轮无GPU/客户端/OS输入或窗口/UAC；待验三档三动画背/斜后周期、idle27、wait腋窝/正面条和自动LOD进退，之后MAIN217移动表现另验。开发MAIN217/桌面MAIN215未改，{len(after)}生产文件哈希保持，个人档未访问，Unity/Claude源未写。首轮沙箱DDC拒写在导入前退出，原失败日志保留；普通用户沙箱外同宿主重试通过。源检查器0.01浮点全等过严改为1e-8单位精度，不重跑已有源采样；缓存清理首试CIM拒绝后普通用户重试。清理两个结束宿主4目录共{int(cleanup['deletedBytes']):,}字节（本轮未编译/封包，不制造大缓存），69个非缓存文件保持，所有输入/原生候选/证据保留。全部自有测试结束，未启动异步GPU任务；HEAD583431f、原26项脏工作保留，Codex未提交。ArtRequests顶部已给原包冻结提示，不开r4、不让作者重复渲染。证据EngineerCharacterR3-20261028/review.json。下方保留过程。
'''
p.write_text(s[:pos]+entry+s[pos:],encoding='utf-8');V.guard()
print(json.dumps(dict(cpuNativePassed=True,checks=counts,gpu=False,installed=False,desktop='MAIN215',protectedFiles=len(after),cleanedBytes=cleanup['deletedBytes']),ensure_ascii=False))
