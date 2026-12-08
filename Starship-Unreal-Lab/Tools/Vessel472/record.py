"""Record native acceptance without promoting CPU pictures or failed Shipping probes."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel472'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import replace_section,atomic_write,crlf
def ref(p):return dict(path=str(p),sha256=sha(p))
c=read(E/'cpu.json');r=read(E/'native-r2/reload.json');a=read(E/'native-r2/assets.json')
assert c['passed'] and r['passed'] and a['passed'] and a['protectedUnchanged']
meshes=r['meshes'];old=sum(sum(x['oldRenderVertices']) for x in meshes.values());new=sum(sum(x['newRenderVertices']) for x in meshes.values())
assert [meshes[n]['triangles'] for n in ('SM_C03_Deck','SM_C03_Interior','SM_C03_Cooling_A','SM_C03_Cooling_B')]==[924,3482,24,24]
assert all(not any(x['newWeakTangents']) for x in meshes.values())
bundle=E/'compare/bundle/manifest.json';assert read(bundle)['candidateManifestSha256']==c['manifestSHA']
gate=L/'Automation/Evidence/Vessel471/compare-r4/gpu-gate.json';g=read(gate);assert not g['eligibleForSustainedGate']
pending=dict(task='MAIN472',status='waiting-for-idle-GPU-and-comparison-harness-fix',source=ref(E/'native-r2/assets.json'),
    packageSHA256=c['manifestSHA'],captureOnly=True,desktopVersion='MAIN464 r3',
    views=[dict(id='aisle-to-cooling',eyeUeCm=[70,200,140],targetUeCm=[-400,290,45],fovHorizontal=76),
           dict(id='seated-front',eyeUeCm=[842,0,220],targetUeCm=[1842,0,220],fovHorizontal=76)],
    heights=[720,1080],states=['before','after'],imagesPerResolution=4,
    conditions=['No user game and continuous 20 seconds GPU <=15%.','Same ordinary scene lights/exposure/camera. No author area lights.',
        'Interior mat_0003 keeps shared screen material; live Slate instruments remain readable.',
        'Only approved mesh/private material bindings differ; fix observed comparison fixture mismatch before rendering.',
        'Install only if actual normal-distance improvement is visible. No repeat freight/mechanism tests.'])
write(E/'pending-captures.json',pending)
receipt=dict(task='MAIN472',package=c['package'],manifestSHA256=c['manifestSHA'],status='native-pass-visual-pending',authorRepairItems=[],
    evidence={n:ref(E/n) for n in ('cpu.json','native-r2/validate.json','native-r2/reload.json','native-r2/assets.json','compare/bundle/manifest.json','pending-captures.json')},
    nativeImportPassed=True,unrealVerified=True,gpuVerified=False,installed=False,authorPackageFlagsUnchanged=True,
    protectedScreens=c['protectedScreens'],renderVertices=dict(before=old,after=new,delta=new-old,reason='UV seam splits only; raw geometry unchanged'),
    findings=['Four meshes retain triangles, two UV channels, slot order, imported normals and zero added collision.',
        'BC sRGB, DX normal linear/no green flip, ORM linear masks, private neutral PBR graph UV0.',
        'Legacy Interior has one weak tangent. All new candidate tangents valid; old placeholder defect reported, not used to reject new asset.',
        'Earlier native failure was a test demanding valid tangents from the legacy placeholder. Saved assets reused for verification and reopen without reimport.'],
    nextAuthorContract=ref(L/'Docs/ArtContracts/ART-SHIP-C03-gear-material-main472.json'),
    blockedVisual=ref(gate),p7FixtureStatus='compare-r4 diagnostics compiled; NullRHI startup stops at outer-region asset admission. No material protection result from that run. Retry this mode only with new evidence.',
    cleanup=ref(L/'Automation/Evidence/Vessel471/compare/diagnostic/cleanup.json'),
    desktop='MAIN464 r3 unchanged',personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False)
write(E/'review.json',receipt)
write(L/'Docs/ArtContracts/ART-SHIP-C03-interior-material-main472-review.json',receipt)
block='''## MAIN472 · P8舱内材质增量验收与起落架材质派工（Codex，2026-11-11）

P8 a940ab58…的35文件与四件原始FBX独立复核通过，仅UV0两数组变化；内衬mat_0003的33面132角点UV逐值一致，继续使用共享MI_mat_0003。四件已隔离原生导入并重开，924/3482/24/24三角、两UV、槽序/法线/零新增碰撞不变；制冷柜的同名槽才用私有MI。三张2048 BC/DX Normal/ORM按sRGB/线性/不翻绿接入UV0，约10.67MiB；渲染顶点5454→6143（+689，UV接缝），源几何不变。旧内衬有一处弱切线，新候选为0；首次检查错把旧占位件也要求有效切线，保留失败，直接复用已存12资产验证重开，未重导。工程回执Vessel472/review.json；原包三个标记不改，无作者返修、重渲或重包。

P7原生证据复用。Shipping夹具首次在空回执对象序列化崩溃，精确代码段符号已定位并修复；随后全场景保护断言失败，三件资源及私有槽已加载。compare-r3诊断因TCHAR标签类型编译失败，r4显式FString后编译通过；NullRHI原样客户端在外缘资源初始化处停止，未进入材质保护诊断，不算通过、不重复同一路线。保留全部失败与r4诊断二进制，GPU空闲后先获取具体组件差异，再做同机位实拍。此工程夹具问题不转给作者盲改资源。

最新门禁：yuanshen.exe运行、GPU约69.5%，未启动新图形测试。P8私有资源已完成无图形cook，待拍仅通道看制冷柜与驾驶座前视，各720p/1080p前后共8图，保留实际舱灯与屏幕；P7/P8均未正式安装。桌面/编辑器仍MAIN464 r3，冷却限速MAIN470仍隔离。只清理已定位崩溃的辅助符号EXE/PDB/MAP三文件798002655字节，原失败客户端、崩溃、精确符号结论、源码与回退保留；个人档完全未访问，Unity和冻结包不动。

已先给Claude完整提示词：仅P1三条腿Outer/Inner/Pad九件，UV0和一套≤1024 PBR、≤4私有MI、≤4MiB；机构/轮廓/舱门/碰撞不动。整船与一处主起落架中景共两组720p前后图，最多两次尝试，无正常视距收益即停。备用同包绑定、回退、隐蔽区和显存表。源SHA与边界见ART-SHIP-C03-gear-material-main472.json；另建p9源/候选目录，P7/P8保持冻结。N374-01留下一次实际UI11，不单独出包。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN472 · P8舱内材质增量验收与起落架材质派工','## MAIN471 · P7外表材质验收与舱内材质派工',block)
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();oldtext='MAIN471：P7外表材质已交并通过独立CPU增量，原生/GPU待验，不重包。下一作者阶段为p8舱内材质：仅甲板、P5内衬、两制冷柜；三屏、几何、共享材质不动。源SHA、预算与停止条件以main471契约为准；备用同包绑定/回退/覆盖表。'.encode()
newtext='MAIN472：P7外表与P8舱内材质已通过独立CPU/隔离原生导入重开，GPU待验、不重包；P8三屏继续共享MI_mat_0003。下一作者阶段按main472契约做P1三条起落架Outer/Inner/Pad九件首版材质：UV0、一套≤1024 PBR、≤4私有MI，几何/机构/舱门不变；两组720p前后图、最多两次尝试。备用同包绑定回退/隐蔽区/显存表。'.encode()
assert raw.count(oldtext)==1;atomic_write(p,raw.replace(oldtext,newtext),expected=raw)
print(dict(status=receipt['status'],renderVertexDelta=new-old,authorRepairs=0,desktop=receipt['desktop']))
