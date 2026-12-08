"""Close the fixed r2 review; preserve frozen art and production, update existing handover records."""
from pathlib import Path
import importlib, datetime, json
V=importlib.import_module('Verify-EngineerCharacter216'); V.guard()
L=V.LAB; O=V.OUT; E=L/'Automation/Evidence'
assert not (O/'review.json').exists()
protected=V.snapshot(); assert protected==V.read(O/'protected-before.json')
old=V.ART.parent/'staging-p1'
assert V.sha(old/'SHA256SUMS.txt')=='eb8a2b5cbba1c45e95a446f42b39a0e08b53e19813e9368af117ea585f7302a5'
old_count=0
for line in (old/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    h,r=line.split(maxsplit=1);r=r.lstrip('*');p=(old/r).resolve()
    assert p.is_relative_to(old.resolve()) and V.sha(p)==h.lower();old_count+=1
n=V.read(O/'native-run.json'); native=Path(n['evidence'])
cpu=V.read(O/'cpu-review.json'); skin=V.read(O/'skin-review.json')
imports=[V.read(native/(phase+'-result.json')) for phase in ('import','reload')]
assert cpu['passed'] and skin['passed'] and all(x['passed'] for x in imports)
plan=V.read(O/'plan.json');h=Path(plan['host'])
assert all(V.sha(h/r)==sha for r,sha in plan['engineerAssets'].items())
assert all(V.sha(Path(n['host'])/r)==sha for r,sha in plan['engineerAssets'].items())
for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):
    assert V.sha(E/name)==V.sha(O/'before-package'/name)
gait=V.read(E/'EngineerGait-20261028/review.json')
assert V.sha(Path(gait['executable']))==gait['executableSha256']
pack=V.read(O/'runtime-package-verification.json')
assert all(V.sha(Path(pack['candidate'])/r)==sha for r,sha in pack['fileHashes'].items())
run=E/'ShippingAcceptance/20261028-165252-fa2838fe'
status=V.read(run/'status.json'); assert status['passed'] and status['pid'] is None
back=V.read(O/'back-probe.json'); source=V.read(O/'back-source.json')
assert all(p['nativePoseErrorCm']<.01 for r in source['measurements'] for p in r['points'])
cleanup=V.read(E/'Cleanup-20261028-170138-486/result.json'); nativecleanup=V.read(O/'cleanup-result.json')
assert cleanup['state']=='completed' and nativecleanup['protectedUnchanged'] and not nativecleanup['remainingTargets']
removed=cleanup['bytesRemoved']+nativecleanup['deletedBytes']
review=dict(task='MAIN216',completedAt=datetime.datetime.now().astimezone().isoformat(),
    passed=False,conclusion='Targeted art weight repair required: E216-01; frozen r2 not installed',
    manifestSha256=V.HASH,sourceFiles=41,hashEntries=40,fileListEntries=39,
    cpu=dict(passed=True,checks=len(cpu['checks']),nativeChecks={x['phase']:len(x['checks']) for x in imports},
             compressedSkinChecks=len(skin['checks']),scope='Source structure, native import/reopen, compressed animation scale/envelope and flat-foot samples; not full deformation acceptance'),
    decisions=dict(speedCmS=47.89,nativeFlatFootSpeedCmS=47.8922429,collisionMovementSpeedCmS=47.8900007136,
       maxWalkDepthCm=54.069061,walkDepthAccepted=True,standingDepthLimitCm=42,maxStandingDepthCm=41.7405,
       radiusLimitCm=30,maxRadiusCm=29.695523,root='root',bones=22,extraArmatureBone=False,
       rootTransform='identity in meshes and all clips',sharedSkeleton=True,handContactDeferred=True),
    actualClient=dict(run=str(run),automatedChecksPassed=True,checks=99,imagesReviewed=18,
       visualAcceptancePassed=False,automaticLOD='engine predicted 0 -> 1 -> 2 -> 1 -> 0 plus reviewed frames',
       skeletalMaterialUsageFixedByCodex=True,scope='Actual Shipping player viewport, transient character, three looping animations and forced/automatic LOD; no formal NPC route/repair integration',
       observationSamples=374,noOSInput=True,nativeWindows=0,networkEndpoints=0,consentProcesses=0,
       originalMaterialFailureRun=str(E/'ShippingAcceptance/20261028-164851-2ea17541')),
    blocker=dict(id='E216-01',files=['fbx/SK_Engineer_LOD0.fbx','fbx/SK_Engineer_LOD1.fbx','fbx/SK_Engineer_LOD2.fbx','source/g006_model.py','source/Engineer_source.blend'],
       evidence=str(run/'engineer-22-01.png'),nativeMeasurement=str(O/'back-probe.json'),sourceCorroboration=str(O/'back-source.json'),
       clip='engineer_idle',frame=27,seconds=.9,lod0EdgeBeforeCm=4.5517561099,lod0EdgeAfterCm=12.3603032229,
       sourceEdgeStretch=source['measurements'][0]['edgeStretch'],maxNativeSourceErrorCm=max(p['nativePoseErrorCm'] for r in source['measurements'] for p in r['points']),
       reason='Central jacket back vertices follow upper arms/thighs, producing long pointed folds and warped stripe in normal rear view',
       target='Local torso weights; sampled central back limb weights <=1e-4; idle frame27 sample edge <=1.5x rest; visually no spikes/pinches across clips. Preserve geometry/style, skeleton, animation, UV/textures and envelope'),
    limits=['FBX bind-pose reconstruction warnings retained; native scale and playback verified',
       'LOD2 flat-foot metric lacks sufficient coplanar sampled sole vertices; full moving foot-slip not verified',
       'Formal character navigation/yield/repair playback and hand/device sockets remain unverified',
       'Non-Shipping VSM warning remains a separate unresolved test; no new claim here'],
    production=dict(formalCharacterInstalled=False,desktop='MAIN215 already published; keep placeholder NPC',
       desktopExecutable=gait['executable'],desktopSha256=gait['executableSha256'],packagePointersRestored=True,
       assetsConfigRuntimeUnchanged=True,protectedHashFiles=len(protected),personalSaveAccessed=False,
       oldP1FrozenHashEntries=old_count,r2FrozenUnchanged=True,unityUntouched=True),
    cleanup=dict(bytesRemoved=removed,logicalGiB=round(removed/2**30,3),directories=8,nativeNonCacheHashesUnchanged=52,
       packageReceipt=str(E/'Cleanup-20261028-170138-486/result.json'),nativeReceipt=str(O/'cleanup-result.json')))
V.write(O/'review.json',review);V.write(O/'protected-final.json',protected)

prompt='''请先读 Starship-Unreal-Lab/Docs/ArtRequests.md 顶部 MAIN216 和共享日志。staging-p1、staging-p1-r2 保持冻结。这轮只处理 E216-01：Unreal 实际背面待机图出现背部尖折、反光条拱起；Blender 源文件 frame 27 也复现，已确认源权重问题。LOD0 顶点5643/5646（LOD1为3478/3480）之间的边由4.5518cm拉到12.3603cm，背部中央混入upperarm与thigh权重；LOD2顶点570的背部中央100%跟随两根upperarm。详细坐标与权重见 MAIN216 的 back-probe.json、back-source.json 和 engineer-22-01.png。请只修三档网格的躯干权重及必要生成逻辑，让腰背正常跟随骨盆/脊柱、袖窿自然过渡，不改变造型、拓扑、UV、贴图、22骨骨架、动作曲线、单位或已通过的root。测量区域/数值见接手说明；不能靠抹平模型、关阴影或改动作隐藏尖折。47.89cm/s原速、约54.07cm行走深度继续接受，30cm径向和42cm站姿深度保持。新交staging-p1-r3，附可编辑源、三LOD FBX、逐帧包络/权重/脚滑复核、背面及斜后必要CPU前后对照和完整清单哈希；未变动作/贴图直接逐字节复用，不重复整套美术或渲染。灰色默认材质是Codex导入器问题，已经修好，无需改材质。维修接触动作/手指骨继续不做。不覆盖Unreal、Unity、个人存档或冻结包，持续记录真实日志；先交资源验收，未做Unreal/GPU即标false。'''
section=f'''## MAIN216：r2 尺寸/播放/LOD 已验，背部权重定向返修（2026-10-28）

**结论：尚不安装正式角色，只返修 E216-01。** 清单 `{V.HASH}` 全40条、39项FILELIST及41总文件一致；旧p1与r2逐字节冻结。源113项、Unreal首次导入/重开及压缩姿态CPU检查通过。22骨、顶骨root、无额外Armature，三LOD和三动画同Skeleton，root平移0/旋转0/缩放1；E214-01关闭，不重复修单位。

实际Shipping玩家视口18图已逐张审阅，99项自动检查通过，三段循环和自动LOD 0→1→2→1→0可用；但背面正常约2.6m视距能看见明显衣服尖折，因此**自动检查通过不等于候选外观通过**。首轮灰色默认材质为Codex漏开SkeletalMesh材质用途，已在隔离材质和导入器修复，复测恢复PBR；不派给作者。保留首次失败、FBX绑定姿势重建警告及全部原始证据。

**E216-01 必需小返修——三LOD躯干蒙皮权重**：`fbx/SK_Engineer_LOD0/1/2.fbx`、`source/Engineer_source.blend` 及 `source/g006_model.py` 的身体分区/权重生成。`engineer_idle` 第27帧（0.9s）的背部中央形成长尖折，橙色反光条被拉成拱形。LOD0顶点5643/5646、LOD1顶点3478/3480之间，绑定边4.5518cm变12.3603cm（2.7155倍）；前一顶点含上臂左右各28.57%、大腿左14.29%，并非合理腰背权重。LOD2顶点570绑定约(-12.3456,0,119.9225)cm，100%权重给两根upperarm，待机后Z约134.6720cm。Blender原源只读同帧复现，原生/源顶点位置误差<0.01cm，不能归因于Unreal着色或导入比例。

**指标/范围**：坐标按UE厘米、+X前向；诊断背部区域为X<−5、|Y|<12、105<Z<142。该中央区域非袖窿，移除upperarm/lowerarm/thigh/calf的错误牵引（合计残留≤1e-4）；合理使用pelvis/spine，袖窿在区域外平滑过渡。诊断两点的idle第27帧边长目标≤绑定1.5倍（≤6.83cm），作为这次可见尖折的局部回归护栏，并非要求全身所有边同阈值。三动作全周期/三LOD在正常背面及斜后视距无尖刺、撕扯、塌陷；不能夹死顶点、抹平造型、减骨、改动作或关阴影凑过。优先只改权重，绑定几何/拓扑/UV/贴图保持；若源顶点编号变化，按报告绑定坐标定位，不靠改编号规避。重测受影响包络及脚滑，保持每顶点≤4权重、归一化、原预算与三档轮廓。

**用户五项答复**：①当前r2需此局部返修；②接受47.89cm/s原速，压缩平脚实测约47.892cm/s，占位实体真实碰撞速度47.8900cm/s；③接受行走最大约54.07cm，42cm只约束idle/wait站姿，实测最大41.7406cm；④root顶骨共22骨，没有额外Armature骨；⑤维修hand_r工具插槽/设备接触点等3B正式角色实测后再给，不加手指骨、不制作接触动画。径向30cm不放宽，实测≤29.6956cm。LOD2平脚采样不足及正式角色移动/让路/维修画面尚待接入后验证，不能用静止展示代替；已完成的MAIN215占位玩法证据保留。

**可直接发Claude**：{prompt}

证据：[验收报告](../Automation/Evidence/EngineerCharacterR2-20261028/review.json) · [真实背面图](../Automation/Evidence/ShippingAcceptance/20261028-165252-fa2838fe/engineer-22-01.png) · [源权重与原生测量](../Automation/Evidence/EngineerCharacterR2-20261028/back-probe.json) · [Blender只读复现](../Automation/Evidence/EngineerCharacterR2-20261028/back-source.json)。开发工程与桌面保持已发布MAIN215，正式角色未装；本轮隔离包禁止发布，生产资源/个人档/Unity不改。新包只交受影响候选与完整引用，不改旧冻结包。

'''
path=L/'Docs/ArtRequests.md';text=path.read_text('utf-8-sig')
start=text.index('## MAIN216：');end=text.index('## MAIN215：',start)
path.write_text(text[:start]+section+text[end:],encoding='utf-8')
path=L/'README.md';text=path.read_text('utf-8-sig')
entry=f'''**MAIN216 角色r2验收（2026-10-28）**：尺寸、22骨共享Skeleton、材质、三动画及三档LOD已做隔离客户端检查，18张真实玩家视口已审；发现背部中央错误权重造成明显尖折，Blender源文件同样复现，已给Claude唯一返修E216-01。正式角色暂不安装，工程/桌面继续下述MAIN215占位版。47.89cm/s原速与约54.07cm行走深度接受，手部接触目标待实测。生产资源、个人档和Unity备用未改；已恢复正式包指针并清理本轮{removed/2**30:.3f}GiB缓存。[背面实机图](Automation/Evidence/ShippingAcceptance/20261028-165252-fa2838fe/engineer-22-01.png) · [完整验收](Automation/Evidence/EngineerCharacterR2-20261028/review.json) · [Claude返修指令](Docs/ArtRequests.md)。

'''
text=text.replace('刚收到r2转MAIN216定向验收；GPU正式动画和非Shipping VSM黄字尚未验完。','r2验收结果见上方MAIN216；非Shipping VSM黄字仍待复核。',1)
pos=text.index('\n\n')+2;path.write_text(text[:pos]+entry+text[pos:],encoding='utf-8')
path=L.parent/'Starship-Interior/docs/并行开发.md';text=path.read_text('utf-8-sig')
heading='## MAIN-216：轮机员 r2 单位返修定向复测（2026-10-28）'
pos=text.index(heading)+len(heading)
entry=f'''

**验收收尾：单位返修通过，背部源权重E216-01需返修，候选未安装。** 第二次Shipping固定phase22共99项/18图、374次普通令牌安全观察完成，0OS窗口/输入/网络端点/consent。所有18图逐张审阅：材质修正后颜色正常、三循环与三LOD自动进退0→1→2→1→0通过基本播放检查；正常背面2.6m处背部明显长尖折、反光条拱起，故不能按自动passed批准整包。原生压缩idle第27帧中央背部4.5518cm边拉到12.3603cm，源权重错误跟随上臂/大腿；Blender只读同帧独立复现2.7155倍，原生/源位置误差<0.01cm。只返修三LOD局部躯干权重及生成器，不改变已验单位、22骨、造型、贴图和动作。具体索引/绑定坐标/护栏、新staging-p1-r3交付与提示词已写ArtRequests顶部，不发送外部会话、不覆盖作者冻结包。

保持47.89cm/s原速与约54.07cm行走深度；42cm仅站姿、30cm径向不放宽；root顶骨没有多余Armature。首次导入器漏开SkeletalMesh材质用途导致灰色默认材质，Codex仅修隔离M_Engineer及导入器，作者无需返工。保留首轮GPU18图、FBX绑定姿势重建警告、CPU筛选失败及所有修正证据；LOD2平脚采样不足、正式角色到岗/让路/维修动态及手部目标未验，静止角色展示不冒称全流程。当前开发/桌面仍已发布MAIN215，占位实体不被未验正式模型替换。

正式三项封包指针已逐SHA恢复MAIN215；生产Content/Config/运行源码与Binaries共{len(protected)}文件哈希保持，原p1的35项及r2的40项哈希不变，个人档未访问、Unity与Claude源未写入。清理两个结束宿主8处可再生缓存{int(removed):,}字节（{removed/2**30:.3f}GiB），原生宿主52非缓存文件哈希不变；隔离模型/材质、包、合成档、首次失败及最终18图均保留。验收已结束，无后台待跑图形任务。证据EngineerCharacterR2-20261028/review.json，最终画面ShippingAcceptance/20261028-165252-fa2838fe；HEAD cb2083a，Codex未提交，原26项脏工作保持。下方为过程记录。
'''
path.write_text(text[:pos]+entry+text[pos:],encoding='utf-8')
V.guard();assert V.snapshot()==protected
print(json.dumps(dict(candidatePassed=False,blocker='E216-01',cpu=len(cpu['checks']),native=review['cpu']['nativeChecks'],
    nativeSourceErrorCm=review['blocker']['maxNativeSourceErrorCm'],cleanupGiB=review['cleanup']['logicalGiB'],protectedFiles=len(protected)),ensure_ascii=False))
