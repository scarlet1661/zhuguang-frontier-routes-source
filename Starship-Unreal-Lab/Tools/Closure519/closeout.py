import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow.shared_markdown import replace_section,atomic_write,crlf
O=E/'normal-r1'
assert read(O/'acceptance-verified.json')['passed'] and read(E/'desktop-installation.json')['version']==519
assert sha(P/'SHA256SUMS.txt')==read(E/'cpu-review.json')['packageSHA256SUMS']
receipt=L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-closure-main519-review.json'
write(receipt,dict(task='MAIN519',authorPackage=str(P),sha256sums=sha(P/'SHA256SUMS.txt'),
    conclusion='Accepted and installed as a clear visual improvement, not complete cavity closure.',
    authorRepairRequired=False,authorRepackageRequired=False,engineeringInstalled=True,unrealVerified=True,gpuVerified=True,
    authorFrozenFlagsUnchanged=True,acceptedDeviation=dict(topCapCm=205,priorApproxCm=195,reason='Native geometry clear and sampled ordinary glazing/screens unaffected.'),
    evidence={str(p):sha(p) for p in [E/'cpu-review.json',E/'native/assets.json',O/'acceptance-verified.json',E/'originals-for-claude.json',E/'desktop-installation.json']},
    integration=dict(mesh=F+'/Meshes/SM_C03_CockpitClosure',material='/Game/Wayfarer/Inspection517/C03Cockpit/Materials/MI_C03_Cockpit517_mat_0028',sceneRow='SM_C03_CockpitClosure',triangles=92,newTextures=0,newMaterials=0,noCollision=True),
    rollback=dict(source=str(E/'production-before/Content/Vessels/C03/bindings.json'),operation='Remove only the added scene.meshes row or restore source if no later edits; program rollback follows normal-r1/installed.json.'),
    residuals=read(E/'cpu-review.json')['residualGap'],lighting='Keep current source lights/exposure. Author tilt hypothesis has limited benefit and a stair tradeoff; not adopted without native evidence.',
    limitations=read(E/'ordinary-visual-observations.json')['limitations'],goalStatus='MAIN518 active; stage one still in progress.'))
sources=[P/'fbx/SM_C03_CockpitClosure.fbx',P/'data/p23-report.json',P/'data/ray-protection.json',P/'backup/lighting-scope.json',
    SHIP/'candidate-p22-cockpit-surfaces/fbx/SM_C03_Interior.fbx',SHIP/'candidate-p18-hull-detail-r1/fbx/SM_C03_Hull.fbx',
    SHIP/'candidate-p8-interior-material/fbx/SM_C03_Deck.fbx',SHIP/'staging-p0/fbx/SM_C03_Glass.fbx',
    L/'Content/Vessels/C03/bindings.json',E/'originals-for-claude.json',receipt]
# Resolve retained hull through the actual P23 source identity, not a guessed directory.
sources[5]=L.parent/read(P/'data/sources.json')['p18r1Hull']['path']
sources[7]=L.parent/read(P/'data/sources.json')['glass']['path']
code=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
backupSources=[code/'Private/WayfarerVesselBinding.cpp',code/'Private/WayfarerEngineerPawn.cpp',code/'Private/WayfarerRobotVisual.cpp',code/'Private/WayfarerBenchKeys.inl',code/'Public/WayfarerRobotVisual.h',
    SHIP/'candidate-p16-coldchain-detail/data/changed-parts.json']
assert all(p.is_file() for p in sources+backupSources)
contract=L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-joints-main519.json'
assert not contract.exists()
write(contract,dict(task='MAIN519 P24',authorWorkAuthorized=True,goal='MAIN518 stage 1: credible continuous cockpit boundaries',
    main='Complete the added cockpit closure with real underside and forward returns where ordinary approach views still reveal the hangar.',
    sources=[dict(path=str(p),sha256=sha(p)) for p in sources],
    sourceScope=dict(replaceOnly='SM_C03_CockpitClosure',reuse='P23 body; P22 installed mat_0028 riser swatch, same UV islands',
        shipCentimeters=True,origin='unchanged C03 ship root',
        allowedRegions=[dict(name='existing closure body',x=[933.5,940],y=[-285,285],z=[100,205]),
            dict(name='deck underside return',x=[929.5,940],y=[-285,285],z=[90,100]),
            dict(name='forward upper/side returns to actual opaque liner or shell',x=[933.5,984],y=[-285,285],z=[100,215])],
        rule='Regions are maximum scope, not boxes to fill. Follow actual opaque structural sections. Do not cap clear glazing. Use complete physical joins, not an outline fitted only to two camera ray sets. Existing screen supports through X932.6 are protected; forward return never extends aft into them.',
        joins='Shared boundary contact is allowed, with no coplanar overlay or intersection into protected solids. Explain any unavoidable residual gap instead of expanding the scope.',
        protected=['all existing geometry except the independent P23 closure','glazing and seated +/-30deg clear sightlines','screens/supports/console/seat','deck walking surface and entry path','original silhouette','collision/mechanisms/camera/light/exposure/gameplay/saves/Unity/frozen packages']),
    budget=dict(totalTrianglesMax=240,newTexture=0,newMaterial=0,slot='mat_0028',uvChannels=2,collision=False,attemptsMax=2,comparisonPairs720Max=2,longRender=False),
    acceptance=['Reduce visible lower/right bright seams in Closure519 approach-after without erasing the real window view.','Normal seated and +/-30deg head turns keep screens and clear glazing unobstructed.','Show actual sectional joins and changed geometry only; sampled ray results are not exact volume proofs.','No normal-distance benefit after two attempts: stop, preserve installed P23 and report exact remaining boundary.'],
    outputs=dict(source=str(SHIP/'source-p24-cockpit-joints'),candidate=str(SHIP/'candidate-p24-cockpit-joints'),required=['only changed FBX and editable source','changed triangles/sections/joins and residual gaps','assembly/material/source-SHA/rollback','two 720p comparison pairs at most','false author validation flags']),
    backup=dict(task='Read-only C03 engineering robot contact mapping; no new motion or render',
        sources=[dict(path=str(p),sha256=sha(p)) for p in backupSources],
        station=read(L/'Content/Vessels/C03/bindings.json')['services']['engineering'],
        installedContactSurface='P16 Cooling_A at Y277; verify actual mapping against the three runtime files, never infer gameplay from a named marker alone.',
        deliverable='backup/engineering-contact-map.json: feet/contact/yaw, skeleton/component/ship coordinate conversion, existing arm_tool rest/extended tip and current surface-normal relation, finite sampled error and missing native checks.',
        stop='If existing runtime state does not drive the animation here, report the source gap; do not invent a successful pose. No skeleton, curves, path, anchor or gameplay edit. Reuse all unchanged robot evidence.')))
block='''## MAIN519 · P23前舱封板已发布；下一项完整接缝收口（Codex，2026-11-14）

MAIN518长期目标第一阶段推进。P23 af60f0bc已通过工作区SHA、独立真实三角截面核对、隔离导入与重开及普通720/1080各6图，安装桌面MAIN519（ea08fd3b…）。走近与坐姿时屏幕后大面积机库透空明显收敛；两侧30度转头未见新增屏面/玻璃遮挡。只增加92三角/一个组件，复用P22私有MI，无新纹理/碰撞/灯光。允许上沿205厘米；没有宣称前舱完全封闭，走近下沿和边角仍有薄亮缝。回执cockpit-closure-main519-review，原图Closure519/originals-for-claude.json。

作者包、旧几何/材质、个人存档和Unity未改；独立合成档、普通权限、零OS窗口/输入，非手动完整航次。冻结包只读身份保持。两灯参数沿用：倾角建议收益有限并减弱楼梯底部，暂不采用。用户已授权必要GPU与其它游戏并行，本轮10FPS静态拍摄、所有自有客户端已退出。

首次720拍摄完整成功，收件器误套旧“四图/换网格”约定；只修明确MAIN519“六图/可见性恢复”解析，按既有build-reuse绑定normal-r1，原程序、原图和原回执不变、不重拍。原生预检曾误把仅在主工程的JSON绑定作为隔离宿主文件；修改保护路径后导入，两次失败记录不删除。BuildCookRun87.12秒，复用2470项输入时间戳；无完整玩法重测。

给Claude（已先在聊天给提示词）：P23通过，无需重包。按ART-SHIP-C03-cockpit-joints-main519.json另做P24前舱接缝完整结构，只替换独立封板；新许可为甲板下Z90–100折边及封板前X933.5–984的真实上/侧返边，最大Z215，不填玻璃、不改既有内衬/船壳/台体/屏/座椅。沿实际断面连接，不只按两个机位裁边；同材质、零贴图、总计≤240三角、最多两试两组720对照，无正常视距收益即停。备用只读核C03 engineering工位、P16接触面与已装机器人动作的坐标/端点关系，一份JSON，不做新动作或渲染。P24是新放开的连接空间，不是重复P23原平板两次尝试。

桌面快捷方式与存档参数字节保持；编辑器模块仍MAIN507、分发ZIP MAIN300分别记账。阶段一仍在进行，长期目标未完成；后续继续材质、运动、一航线与两港代表区域，不扩新玩法。必要回退/原图/缓存保留，本轮没有额外磁盘清理授权清单，不删除它们。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN519 · 第一阶段P23封板','## MAIN518 · 长期美术目标已启用',block+'\n')
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();text=raw.decode('utf-8')
old='当前阶段；Claude按MAIN517契约做P23及两灯只读分析，尚不宣称新封板通过'
assert text.count(old)==1;text=text.replace(old,'当前阶段；P23已安装MAIN519，大面积透空改善；两灯保持，P24接缝结构另目录制作，机器人接触只读映射为备用',1)
a='下一动作：核对P23冻结交付身份，交齐后只验封板新增视线/相交/绑定风险与两档代表视图；利用作者两灯分析确定是否存在可证实的照明改动，不预先提高曝光或重画已验材质。其后按本表顺序制定具体范围。各阶段充分通过即发布并推进下一项，全部里程碑达成才关闭长期目标。'
b='下一动作：MAIN519已完成P23原生及两档普通实拍并更新桌面；只对新许可的甲板下折边/封板前返边做P24完整接缝候选，工程保持灯光/曝光并查实际暗部原因。备用为C03现有engineering机器人接触映射，不新建动作。后续按本表推进，不重做P16–P23已验部分；阶段一仍在进行，全部里程碑达成才关闭长期目标。'
assert text.count(a)==1;text=text.replace(a,b,1);atomic_write(p,crlf(text),expected=raw)
write(E/'closeout.json',dict(passed=True,goalActive=True,stage=1,receipt=str(receipt),contract=str(contract),desktop=str(E/'desktop-installation.json'),authorPackageUnchanged=True))
print('MAIN519 published and recorded; P24 + independent contact mapping ready to author.')
