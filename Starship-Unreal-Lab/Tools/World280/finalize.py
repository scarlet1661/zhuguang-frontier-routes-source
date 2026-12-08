"""Write the bounded MAIN280 receipt; never modify the author's candidate."""
import sys,json,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
from trial import LAB,OUT,ART,R,W,sha,B

cpu=R(OUT/'cpu-review.json');native=R(OUT/'native-basis.json');gpu=R(OUT/'gpu-review.json');sky=R(OUT/'independent-silhouette.json');clean=R(OUT/'cleanup.json')
assert cpu['passed'] and native['passed'] and gpu['passed'] and sky['passed'] and clean['deleted']
base=Path(R(OUT/'run.json')['evidence'])
assert B.snapshot()==R(base/'production-before.json')
before=R(base/'inputs-before.json')
protected=('staging-p0\\','prep-p1\\','staging-p1-material-sample\\','source-p1terrain\\','trial-p1-terrain\\run-09\\')
assert all(sha(ART/k)==v for k,v in before.items() if k.startswith(protected))
committed=R(OUT/'rejection-evidence.json')['sha256']
changes={k:dict(before=v,now=sha(LAB.parent/k)) for k,v in committed.items() if sha(LAB.parent/k)!=v}
doc='Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1/source-p1terrain-r2/CANDIDATE-R2.md'
assert set(changes)<=set([doc]),changes
if changes:
    # Claude is assembling a newer candidate concurrently. It is not this receipt's input.
    frozen_doc=subprocess.run(['git','show','a65e111:'+doc],cwd=LAB.parent,capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW).stdout
    (OUT/'CANDIDATE-R2-a65e111.md').write_bytes(frozen_doc)
    diff=subprocess.run(['git','diff','--',doc],cwd=LAB.parent,capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW).stdout
    (OUT/'concurrent-author-document.diff').write_bytes(diff)
W(OUT/'author-closeout-changes.json',changes)
contract_rel='Docs/ArtContracts/ART-WORLD-03-terrain-r2-main280.json'
prompt='''先读 ArtRequests 顶部 MAIN280 和 Docs/ArtContracts/ART-WORLD-03-terrain-r2-main280.json。r2 已通过默认参数复现、原生基底和指定镜头诊断，暂无作者阻断返修；冻结 a65e111 / run-15，不重出 E277-01，不重新减面或翻边。

继续大项“石脊矿港 P1 完整场景交付准备”：在独立 prep-p1-integration 目录补齐八块地形三档的装配索引、实际材质槽名映射、源文件与资源 SHA 引用、按最近包围盒距离的 LOD 元数据和只读打包检查。复用现有24件和已交贴图，不重复生成；已有对应资料直接引用，完成过的只交路径。保留30/100km候选起点、分辨率/FOV换算、10%回滞和近港LOD0；不能改变当前场景加载范围。废石场用 DumpRock，现装道路仍用 VHaulRoad，不擅换 HaulRoad。

说明中把0.46px注明为原栅格采样结果，并引用MAIN280独立三角边检查约0.536px和Unreal指定点0.923px；不要改旧记录或为了数字重做模型。补齐后交给Codex做完整游戏的自动LOD/抗锯齿与19°光照验收；正式LOD包、正式替换和发布仍暂缓。保留坑位、太阳、碰撞、港坪、run-09及冻结包，不改Unreal/Unity/存档；后台CPU、无窗口键鼠，持续记录共享日志。明确阻断小修优先，修完立即回主任务；非阻断精修后置。'''
receipt=dict(task='MAIN280',date='2026-11-01',authorCommit='a65e1113a266402e6defbcd60a66a9e0408307de',
    status='r2 CPU candidate and bounded native diagnostics accepted; no author blocking repair; no formal terrain replacement',
    cpu=dict(defaultDriver=True,run15ArraysIdentical=24,run09IdenticalMeshes=21,changedMeshes=['Near_NE LOD0','Near_NE LOD1','Near_NE LOD2'],lodChecks=[13,13,13],negativeControls=3,
        nearLod1Triangles=[4476,4518,11136,4568],nearLod2Triangles=[1838,2234,6994,2376],budgetOrder=['SW','SE','NW','NE'],
        fadeMaxSlopeDeg=48.8,fadeOneMetreMaxDeltaM=.257,prepReferenceChanges='dumpTier3_toe point12 +0.351m only',dumpRockFaces=[685,527,189],zeroTangentCorners=0),
    native=dict(changedMeshesImportedAndReopened=3,unchangedOther21='Reused MAIN277 native assets; exact r2/run09 source array identity',maxPositionErrorCm=max(x['maxPositionErrorCm'] for x in native['meshes']),
        maxNormalAngleDeg=max(x['maxNormalAngleDeg'] for x in native['meshes']),maxTangentAngleDeg=max(x['maxValidTangentAngleDeg'] for x in native['meshes']),zeroTangentVertices=0,basisWarnings=0,fullPrecisionUV=True,highPrecisionBasis=True,recomputeNormals=False,recomputeTangents=False),
    gpu=dict(performed=True,scope=gpu['scope'],projectionDeltaPx=gpu['projectionDeltaPx'],pairs=gpu['pairs'],positiveControlChangedPixels=gpu['positiveControlChangedPixels'],rasterMetricNote=gpu['rasterMetricNote'],
        independentTriangleEdgesMaxPx=max(x['triangleEdgesMaxPx'] for x in sky['checks']),independentConfigurations=len(sky['checks']),notContinuousHausdorffBound=True),
    blockingAuthorRepairs=[],nonblockingNotes=[dict(file='CANDIDATE-R2.md section3 / future integration notes',observed='0.46px is the author 8m-height-raster/160-column estimate. Independent triangle-edge upper-envelope sampling at 0.25px reaches 0.536230827px; still below 1px.',expected='Keep the frozen document unchanged; distinguish measurement methods in next integration notes and reference MAIN280.'),
        dict(file='future runtime LOD validation',observed='Thin far strips have isolated raster pixel visibility changes. In the requested pitched view, x1753 column top skips from y3 to y7; nearest 2D coverage distance is 1px.',expected='Keep the original failed column metric and images; validate real automatic transitions with production AA at 1080p/720p before installation. No author topology change requested.')],
    pending=['Shipping automatic LOD across thresholds with 10% hysteresis and production AA','Complete mine scene / 19-degree sun material readability and road interfaces','Full gameplay landing, boarding, loading/unloading after any future installation'],
    firstGpuAttempt=gpu['firstAttempt'],protection=dict(productionUnchanged=True,authorTestedCodeUnchanged=True,concurrentAuthorDocChanges=changes,frozenPackagesUnchanged=True,personalSaveAccessed=False,unityTouched=False,nativeWindows=0,osInput=False,ordinaryToken=True,endpoints=0,allOwnedTestsExited=True),
    cleanup=clean,formalLodPackageHeld=True,terrainReplacement=False,desktopUpdated=False,unrealVerified=False,gpuVerified=False,installed=False,
    flagsExplanation='Original package-wide flags remain false: only the listed candidate CPU/native/fixed-camera scope is accepted. Author files are untouched.',
    evidence=dict(cpu='cpu-review.json',native='native-basis.json',independent='independent-silhouette.json',gpu='gpu-review.json',images='lod-comparison.png',render=gpu['evidence']),claudePrompt=prompt)
W(OUT/'review.json',receipt)
W(LAB/contract_rel,dict(id='ART-WORLD-03-terrain-r2-main280',task='MAIN280',basedOn='ART-WORLD-03-terrain-trial-main277.json',status=receipt['status'],
    blockingAuthorRepairs=[],formalLodPackageHeld=True,formalTerrainReplacementAllowed=False,keepGeometryAndEnvironment=['r2 / run-15','P0 pit position','MAIN257 sun','NoCollision','port pad','existing scene load lifecycle'],
    allowedNext='P1 assembly/material/LOD metadata and read-only delivery preparation only; use existing verified assets by SHA, no repeated geometry generation or formal release.',
    gpuScope=receipt['gpu'],pending=receipt['pending'],review='../../Automation/Evidence/MiningTrial280-20261101/review.json',claudePrompt=prompt))
requests=LAB/'Docs/ArtRequests.md';text=requests.read_text('utf-8')
heading='## MAIN280 · 矿港 r2 复核通过；继续 P1 场景交付准备'
assert heading not in text
section=f'''{heading}

默认工具链复现24/24与run-15相同，三档13/13、三反例、坡顶渐出与DumpRock分区通过。东北三档原生导入和独立重开无零切线、无新增基底告警；其余21件按源数组一致复用已验资产。GPU指定点0.923px，独立三角边天际线约0.536px；固定LOD对照通过。不是完整游戏自动LOD/抗锯齿或19°材质验收，正式地形、客户端不改，三个作者标记仍false。暂无作者阻断。[回执](../Automation/Evidence/MiningTrial280-20261101/review.json) / [契约](ArtContracts/ART-WORLD-03-terrain-r2-main280.json)。

**给 Claude 的提示词**

{prompt}

'''
index=text.index('\n\n')+2;requests.write_text(text[:index]+section+text[index:],'utf-8')
log=LAB.parent/'Starship-Interior/docs/并行开发.md';text=log.read_text('utf-8');end=text.index('## MAIN279')
assert text.startswith('## MAIN280')
entry=f'''## MAIN280 · 矿港地形 r2 候选复核完成（2026-11-01）

- 基线a65e111，已读ART-GP与CANDIDATE-R2。原驱动默认参数在全新证据目录复跑，24网格逐数组与run-15一致；对run-09只有NE三档变，其余21件不变。获准预算三档13/13，三个篡改反例命中各自项；10m坡顶渐出48.8°/0.257m，DumpRock分区685/527/189面，全部零切线0。新prep只变dumpTier3_toe[12] +0.351m。
- 隔离原生导入并独立重开NE三档，源法线/切线不重算、高精度基底，最大法线误差{receipt['native']['maxNormalAngleDeg']:.6f}°、切线{receipt['native']['maxTangentAngleDeg']:.6f}°，无零切线或新增相关告警；未变21件复用MAIN277资产。未写正式Content、配置或地图。
- 无玩家且GPU持续空闲后进行无窗口原生SM5诊断。指定1920×1080/52°机位的目标投影为(1901,11)，两高度投影相距0.9232697px；实际资产/面数逐件断言。指定LOD0→1变化21像素，水平天际线LOD0→2变化12像素，最近轮廓覆盖距离均1px。正控Far_W抬100m改变2423像素。独立24组实际三角边上包络复核最大0.5362308px；作者0.46px仅为原栅格采样结果，不是连续全局上界。
- 保留失败依据：首轮静态组件拒绝SetStaticMesh，且材质别名错误，该组图不计通过；修正隔离夹具为Movable、加载正确现有材质名、校验实际网格后复拍。指定倾斜镜头x1753一个孤立像素消失，按列顶部由y3跳至y7，二维最近覆盖仍1px；原始4px列指标保留，不冒充对应顶点偏移。真实AA/自动LOD时间连续性仍待测。此次非Shipping、非完整Play/材质审美验收。
- 首次CPU启动在窗口枚举失败后停止，无生成输出。自动审批曾拒绝重试；核对发现变更是Claude同时添加的未入库诊断，而非任务子进程写冻结包；增加覆盖整个作者目录的只读审计后获准重跑。a65e111测试用代码、r1、run-09及三个冻结包保持。收尾时Claude扩写CANDIDATE-R2第9节并新增打包诊断，本回执保留a65e111原说明和差异，只验原请求，不把仍有RUN18占位的新候选算完成；未回滚作者工作。
- 原生窗口0、输入0、端点0、普通令牌，所有自有测试均结束。清理本轮插件Intermediate {clean['bytes']/1024/1024:.2f}MiB，二进制/源码/资产与失败证据保留。个人PlayerData未枚举或访问，Unity/试玩275/桌面259-r3/Play238不动。暂无作者阻断；原作者三个标记保持false。正式LOD包、地形替换和发布仍held，Claude继续P1装配/材质/LOD索引与只读交付准备，已有数据按SHA复用，不重复造型精修。
- 回执 `Starship-Unreal-Lab/Automation/Evidence/MiningTrial280-20261101/review.json`，接手契约 `Docs/ArtContracts/ART-WORLD-03-terrain-r2-main280.json`；ArtRequests顶部已更新。后续工程重点为完整游戏自动LOD、抗锯齿及19°太阳材质/道路接口，不能用本轮固定镜头替代。无提交。

'''
log.write_text(entry+text[end:],'utf-8')
agents=LAB/'AGENTS.md';text=agents.read_text('utf-8');index=text.index('\n\n')+2
assert '- MAIN280完成' not in text
agents.write_text(text[:index]+'- MAIN280完成：a65e111 r2默认链24/24复现、三档13/13/三反例、NE三档原生基底及重开通过；GPU指定点0.923px，独立三角边天际线0.536px，固定LOD最近覆盖1px。首轮静态换网格失败不计通过，后续夹具断言真实资产/面数；孤立像素列跳4px证据保留，正式AA/自动LOD/完整场景待验。原生诊断仅在临时Mining280，正式包/地形held；作者无阻断，只做P1装配材质LOD交付准备。无窗口输入端点UAC/个人档访问，源与冻结包保护不变，已清4.02MiB插件Intermediate，所有测试结束。回执MiningTrial280-20261101/review.json。\n\n'+text[index:],'utf-8')
print('MAIN280 receipt, contract, ArtRequests and existing shared log updated; production unchanged.')
