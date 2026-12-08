"""Close R2 without publication and dispatch a bounded surface-continuity sample."""
import datetime
from pathlib import Path
import common as c
import capture

def main():
    visual=c.read(c.ROOT/'isolated-visual-review.json')
    c.require(visual['technicalPass'] and not visual['visualApproved'],'This closeout is for rejected R2')
    capture.configure(c.SHA);compiled=c.read(capture.OUT/capture.BUILD_DIR/'build.json')
    for height in (720,1080):c.require(capture.accepted(capture.OUT/capture.BUILD_DIR/str(height),compiled['sha'],height),'Completed captures required')
    desktop=c.read(c.LAB/'Automation/Evidence/Exterior421/desktop-installation.json')
    editor=c.read(c.LAB/'Automation/Evidence/Exterior421/editor-installation.json')
    c.require(c.sha(Path(desktop['executable']))==desktop['executableSha256']==capture.BASE_EXE_SHA,'Desktop identity changed')
    for row in desktop['links']:c.require(c.sha(Path(row['path']))==row['sha256'],'Shortcut identity changed')
    c.require(c.sha(Path(editor['module']['path']))==editor['module']['sha256'],'Editor identity changed')
    c.require(capture.sources()=={k.removeprefix('WayfarerRuntime/'):v for k,v in compiled['productionSources'].items()},'Production source changed')
    c.require(not (c.LAB/'Content/Exterior423').exists(),'Rejected candidate installed')
    c.preflight()
    art=c.PACKAGE.parent;pkg=art/'candidate-starboard-section-p0'
    source_index=c.read(c.LAB/'Automation/Evidence/Exterior406/source-index.json')['parts'];parts=[]
    for part,tri,name in [('part_02488',2332,'Hull_PowerShoulder_S'),('part_02479',1658,'Hull_EngineCowl_S')]:
        src=pkg/'fbx'/(part+'.fbx');native=c.LAB/f'Content/Exterior412/Meshes/batch_013_{part}.uasset'
        old=next(r for r in source_index if r['id']==part)
        parts.append(dict(id=part,name=name,fbx=str(src),sha256=c.sha(src),nativePath=str(native),nativeSha256=c.sha(native),triangles=tri,originUeCm=old['originUeCm'],slotMaterials=c.read(pkg/'data/candidate.json')['parts'][part]['slotMaterials']))
    refs=[pkg/'README.md',pkg/'data/normal-sources.json',pkg/'data/contacts.json',pkg/'data/roles.json',pkg/'data/changed-faces.json',pkg/'data/cowl-mirror.json']
    cp=c.LAB/'Docs/ArtContracts/ART-K01-01-surface-continuity-main423.json'
    c.require(not cp.exists(),'Existing next contract retained')
    contract=dict(task='MAIN423-NEXT',assetId='ART-K01-01',author='Claude',prototypeOnly=True,
        purpose='Improve visible surface continuity of the existing right power shoulder and engine cowl without changing the silhouette or redoing roof colour trials',
        outputDirectory=str(art/'candidate-starboard-surface-p0'),parts=parts,
        actualEvidence=dict(index=str(c.ROOT/'originals-for-claude.json'),sha256=c.sha(c.ROOT/'originals-for-claude.json'),view='rear-before at 720/1080 is installed MAIN421 appearance; rear-after contains rejected roof R2',
            observation='Broad light/dark facets remain on the near-side shoulder/cowl; causal classification is still required, not a finding of corrupt normals'),
        references=[dict(path=str(p),sha256=c.sha(p)) for p in refs],
        primary=dict(firstStep='Locate the single most visible patch on these two parts in the provided rear-before originals. Map it to face/corner IDs and distinguish an intentional panel fold, geometric curvature, normal discontinuity, and light response. Reuse prior source-normal reports; do not rescan the whole ship.',
            candidate='Only if normal/tangent continuity can improve that patch while preserving design creases, produce one combined two-part candidate (unchanged part referenced, not repacked). This first sample allows explicit corner normals and corresponding tangent/binormal updates only.',
            allowed=['Explicit corner normals within identified continuous painted surfaces','Tangents/binormals recomputed consistently for those changed corners and current UV0'],
            forbidden=['Any vertex movement, topology or triangle-count change','UV0/UV1, material indices/order, textures, instance parameters, lighting or exposure changes','Global smooth-all or smoothing across assembly seams/material-role boundaries','Changing the prior protected designed twist corners or undoing E409-01 source-normal restoration','Silhouette, openings, contact points, thin shell thickness, canopy, main hull, roof, exhaust, tail seals, interior, collision, sockets, animation, gameplay or saves'],
            handling='Preserve genuine planar faces and folds; do not round the whole shoulder into an inflated shape. No face-normal fallback, inverted normals or new highlight bands.'),
        backup='In the same package, verify changed-corner map, unchanged arrays, contact seams and cowl leading-edge highlights at the same whole-ship view; reuse prior contact/collision evidence. No separate package, long animation or duplicate renders.',
        minimumDelivery=['One or two changed FBX files only, editable normal-processing source and an explicit changed-corner list','Reference unchanged FBX/materials/textures by path and SHA','At most one 720p whole-ship before/after pair plus one tightly scoped diagnostic if necessary; CPU previews labelled as such','Short README with visible benefit and limitations, SHA list; flags remain false'],
        budget=dict(newTriangles=0,newSlots=0,newTextures=0,newInstances=0,internalTrials=2,maxPreviewMinutes=10,threads=4,useGpu=False),
        acceptance=['All immutable arrays identical to the stated installed FBX; no silhouette/contact/collision change','The identified artifact is reduced at normal whole-ship view, with true panel breaks retained','No new broad waviness, collapsed highlight, bright seam or shading inversion','Engineering checks only new basis delta, one necessary native check, then two resolutions at the same camera'],
        stopConditions=['If the visible break is an intentional geometric fold or needs geometry/lighting/shared-material changes, report the exact patch and dependency; do not export a pretend fix','If two cheap internal trials have no normal-distance benefit, stop; do not make R2/R3 micro-iterations','Do not modify the frozen roof R1/R2, existing right/left source packages, formal Unreal, Unity or saves'],
        engineeringNext='Investigate material response versus hangar illumination separately before another roof texture iteration; no lighting change authorized to the author.',
        unrealVerified=False,gpuVerified=False,installed=False)
    c.write(cp,contract)
    prompt=f'''先读 ArtRequests MAIN423、《美术资源与优化清单》和 Docs/ArtContracts/{cp.name}。

验收结论：顶部后段 R2（449f5cae…）32文件、398面增量和原生导入重开通过，720p/1080p共4张实拍已完成。新增浅灰涂层可见，但整船质感收益不足，不安装。顶部R1/R2收口，没有作者阻断返修，不再加深色块或重复出贴图；冻结原包。

主要任务：右舷动力肩 part_02488 与发动机罩 part_02479 的表面连续性样段，另开 candidate-starboard-surface-p0。基底只用已安装的 candidate-starboard-section-p0/fbx 两件（完整SHA见契约），不是最初Unity原件，也不镜像覆盖右舷形状。实拍与SHA：{c.ROOT/'originals-for-claude.json'}；以 rear-before 为现装基线。

先把后方整船视角最明显的一处明暗分面对应到具体面/角点，区分设计折面、实际曲面、角点法线与受光，不直接认定坏法线。复用旧 normal-sources/contacts/roles 与 E409-01 结论，不重做全船扫描或之前已验的凸棱柔边。若在不改设计折线下能改善，只改该连续漆面的显式法线与相应切线/副切线，交一份完整候选；未改的那件按SHA引用。

边界：2332/1658三角、全部顶点/拓扑/轮廓/接触点、两层UV、材质槽/面材质和贴图逐项保持；新增面、材质、贴图均0。原受保护的设计扭面角点和E409-01恢复不撤销。保留板件平面、真折线、装配缝与薄壳，不能一键全平滑成鼓包，不能靠改光照或颜色掩盖。内饰、碰撞、喷口和机构不动。

备用项紧接主项：同包检查改动角点表、未改数组、接缝与发动机罩前缘高光；旧碰撞/接触证据引用，不重复测。最多一组720p同机位作者前后图，必要时一张局部诊断；CPU总预览≤10分钟、4线程、不用GPU、不渲长片。两次低成本试做仍无收益，或必须改几何/保护法线/光照时，交具体定位与依赖后停止，不制造无收益FBX。

最小交付是变动FBX、可编辑处理源、角点清单、简短README/限制与SHA。三个作者标记保持false，工程只验新增部分。不要改任何冻结包、Unreal正式工程、Unity或存档；N374-01继续随下次实际UI交付合并。
'''
    (c.ROOT/'claude-prompt.txt').write_text(prompt,'utf-8')
    result=dict(task='MAIN423',at=datetime.datetime.now().astimezone().isoformat(),result='R2 technical acceptance complete; visible benefit insufficient, not installed',
        cpu=dict(passed=True,receipt=str(c.CPU),sha256=c.sha(c.CPU)),
        native=dict(passed=True,receipt=str(c.ROOT/'native/native-assets.json'),sha256=c.sha(c.ROOT/'native/native-assets.json')),
        gpu=dict(executed=True,technicalPass=True,visualApproved=False,images=4,receipt=str(c.ROOT/'isolated-visual-review.json')),
        candidateManifestSha256=c.SHA,installed=False,desktopVersion=421,editorVersion=421,desktopAndEditorIdentityUnchanged=True,
        personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,backgroundTaskRunning=False,
        cleanup=c.read(c.ROOT/'cleanup.json'),authorBlockingIssues=[],
        nextAuthor=dict(contract=str(cp),sha256=c.sha(cp),primary='Right shoulder/cowl surface continuity, only bounded normal/tangent change',backup='Same-package seams and immutable-array protection'),
        claudePrompt=str(c.ROOT/'claude-prompt.txt'))
    c.write(c.ROOT/'review.json',result);c.write(c.LAB/'Docs/ArtContracts/ART-K01-01-top-aft-main423-review.json',result)
    pending=c.read(c.ROOT/'pending-captures.json');pending.update(completed=True,closed=True,commands=[],result=result['result']);c.write(c.ROOT/'pending-captures.json',pending)
    summary='''## MAIN423 · 后段 R2 实拍完成，无足够收益不安装（Codex，2026-11-10）

candidate-top-aft-r2（449f5cae…、32文件）增量CPU、四个私有资产原生创建/重开与两档整船同机位4图已完成。只改398面UV0/第六槽并加1K BC/ORM，几何/法线/其它材质槽与未选面保持。测试程序6841e4a0…，无玩家游戏且连续20秒低GPU后运行，当前资产/相机/曝光/独立档一致；全部测试退出，无OS窗口、输入、授权事件或个人档访问。

**结论：技术通过，视觉改善不足，不安装。** 散热器后方浅灰涂层可辨，但主要改变小块中段，整船大面仍发白、分面感仍在；不把像素差或CPU预览当质量提升。顶部R1/R2都收口，不继续调色或重包。本轮普通发布不启动，桌面与编辑器保持MAIN421，程序/模块/原快捷方式SHA未变。完整游戏隔离原图及SHA见 `Exterior423/originals-for-claude.json`；人工审图 `isolated-visual-review.json`，总回执 `review.json`。未进行人工航行或动态闪烁测试。

**给Claude（已先在聊天告知）**：主任务转已装右动力肩02488/发动机罩02479的表面连续性样段。先把本轮实拍最明显一处对应到面/角点，区分真实折面与法线/受光；只在不改轮廓、几何、保护扭面与材质的条件下调整局部法线/切线。不能一键全平滑、撤销E409-01或重做已验柔边。备用同包接缝/前缘高光/未改数组检查。契约 `ART-K01-01-surface-continuity-main423.json`；完整提示词 `Exterior423/claude-prompt.txt`。两次低成本尝试或需要超范围即停，不以重复制作维持忙碌。工程后续把光照/材质响应作为独立定位项，尚未认定过曝或坏法线，也未改灯光。

仅清理本轮关闭宿主可再生缓存126071547字节（约120.2MiB），临时客户端已自动删除；原图、失败证据、热编译缓存、现装/回退与冻结作者包保留。不重跑无关货运/维修；无后台任务。N374-01仍并入下一次实际UI交付。

'''
    for p in (c.LAB/'Docs/ArtRequests.md',c.LAB.parent/'Starship-Interior/docs/并行开发.md'):
        raw=p.read_text('utf-8-sig');a=raw.index('## MAIN423 ');b=raw.index('## MAIN422 ',a);p.write_text(raw[:a]+summary+raw[b:],'utf-8')
    p=c.LAB/'Docs/美术资源与优化清单.md';raw=p.read_text('utf-8-sig');anchor='## 按当前收益排序的资源清单\n\n'
    text='MAIN423：R2后段398面独立1K贴图候选已完成原生与两档4图，正常整船收益不足，不安装；顶部R1/R2收口，桌面/编辑器MAIN421保持。下一项已先在聊天告知：右动力肩02488/罩02479表面连续性，锁定现装基底，仅具体连续面法线/切线候选；备用同包接缝与不变数组，契约surface-continuity-main423。超出几何/保护扭面边界或两次无收益即停，不继续顶部调色。\n\n'
    c.require(anchor in raw,'Checklist anchor');p.write_text(raw.replace(anchor,anchor+text,1),'utf-8')
    print('MAIN423 closed: four current originals, no production install, bounded next contract written.')
if __name__=='__main__':main()
