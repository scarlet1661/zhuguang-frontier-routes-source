"""Close the four-frame T2 R1 comparison and issue one bounded texture task."""
import datetime
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import capture
import common as c


def run():
    capture.configure(c.SHA)
    out = capture.OUT
    compiled = c.read(out/capture.BUILD_DIR/'build.json')
    images=[]
    samples=[]
    for h in (720,1080):
        folder=out/capture.BUILD_DIR/str(h)
        assert capture.accepted(folder,compiled['sha'],h)
        s=c.read(folder/'status.json')
        assert not Path(s['fixture']).exists(), 'Finished test clone still exists'
        assert not (folder/'authorization.json').exists()
        for name,digest in c.read(folder/'originals.json').items():
            images.append(dict(path=str(folder/name),sha256=digest,height=h,state=Path(name).stem,
                               sourceReceipt=str(folder/'status.json')))
        samples += c.read(folder/'phase-108.json')['presentationMetrics']['samples']
    assert len(images)==4
    review=dict(task='MAIN422',at=datetime.datetime.now().astimezone().isoformat(),
        passed=True,reviewMeaning='Four-frame review completed; candidate visual approval is false',
        technicalPass=True,visualApproved=False,installed=False,
        candidateManifestSha256=c.SHA,exeSha256=compiled['sha'],images=images,
        finding='At both whole-ship resolutions, the new rear-roof paint is only a slight tone change. Large pale surfaces and faceted appearance remain; no sufficient visible improvement to justify release.',
        bindingVerified=True,sameCameraExposureAndState=True,
        selected='keep MAIN421; close T2 R1 without colour iterations',
        limits=['Fixed docked whole-ship camera, not manual flight or dynamic shimmer testing.',
                'Shading cause probe found no >1 degree discontinuity across the 552 internal edges of this 398-face scope; this does not identify the cause of all visible whole-ship facets.'],
        desktopVersion=421,editorVersion=421,personalSaveAccessed=False)
    c.write(c.ROOT/'isolated-visual-review.json',review)
    index=dict(task='MAIN422',captureType='Isolated full-game Shipping comparison; not production installation or manual play',
               exeSha256=compiled['sha'],candidateManifestSha256=c.SHA,images=images)
    c.write(c.ROOT/'originals-for-claude.json',index)

    desktop=c.read(c.LAB/'Automation/Evidence/Exterior421/desktop-installation.json')
    assert c.sha(Path(desktop['executable']))==desktop['executableSha256']==capture.BASE_EXE_SHA
    for row in desktop['links']: assert c.sha(Path(row['path']))==row['sha256']
    editor=c.read(c.LAB/'Automation/Evidence/Exterior421/editor-installation.json')
    assert c.sha(Path(editor['module']['path']))==editor['module']['sha256']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in compiled['productionSources'].items()}==capture.sources()
    assert not (c.LAB/'Content/Exterior422').exists()

    old_contract=c.LAB/'Docs/ArtContracts/ART-K01-01-top-aft-main421-r1.json'
    scope=c.read(old_contract)['sourceScope']
    art=c.PACKAGE.parent
    base=art/'candidate-starboard-hull-p0/fbx/part_02484.fbx'
    assert c.sha(base)=='a98728f40414743b642ee266922dac18de3261861cc4ff7ee2690a99df03a959'
    contract=dict(task='MAIN422-R2',assetId='ART-K01-01',author='Claude',
        state='author candidate authorized; production integration requires engineering visual review',
        purpose='A visible industrial painted-surface sample for the same rear roof. R1 constant-colour reuse is closed.',
        outputDirectory=str(art/'candidate-top-aft-r2'),
        base=dict(path=str(base),sha256=c.sha(base),reason='Installed right-only MAIN421; exclude rejected T1 and T2 R1'),
        selection=scope,
        allowedChanges=dict(uv0='Only corners of the same 398 white-listed faces',
            materialIndices='Only the same 398 faces, assigned to one appended slot mat_k01topaft_r2',
            existingSlots=['mat_0237','mat_0239','mat_0241','mat_k01port','mat_k01starboardhull'],
            newSlot='mat_k01topaft_r2',maximumSlots=6,
            newTextures=[dict(name='T_K01TopAftR2_BC.png',size=[1024,1024],colorSpace='sRGB'),
                         dict(name='T_K01TopAftR2_ORM.png',size=[1024,1024],colorSpace='linear',channels='R AO / G roughness / B metallic')],
            newMaterialInstance='MI_K01TopAftR2',parent='/Game/Exterior408/Materials/M_K01_Surface',
            normalMap=False,emissive=False,opacity=False,newShader=False),
        immutable=['6979 triangles, vertex positions, topology/corner order, bounds and silhouette',
            'All normals, tangents, binormals, UV1, transforms, pivots and coordinates',
            'All unselected UV0/material indices; first five slots and their existing bindings',
            'T1 700 faces, right hull 598 faces, module band mat_0241, tail face, shoulder/cowl meshes',
            'Interior, collision, doors/ladders, gameplay and saves; all existing frozen packages'],
        artDirection=dict(goal='Readable panel-scale paint and roughness, restrained edge use consistent with actual geometry; keep existing off-white industrial identity',
            avoid=['Uniform tint-only changes','High-frequency scratch noise or a dirt wash over the whole sample',
                   'Fake vents/bolts/new functional panels, fake cast shadows or broad baked directional lighting',
                   'Making the full sample dark/metallic to force contrast','Changing ship lighting/exposure to improve the comparison'],
            seamRule='Align visible changes to existing structure. Preserve a quiet matching border; do not add new seams across smooth sheet areas.',
            reflectionRule='Paint remains nonmetallic; larger roughness zones should have a physical reason. No normal-map detail with the old tangent basis.'),
        resourceBudget=dict(texturePages=2,maxPixelsPerPage=1048576,newSlots=1,newInstances=1,
            fullMipEstimateMiB={'BC1pair':1.333,'BC3orBC7pair':2.667},
            note='Format estimate only, not measured GPU allocation. No 2K/4K or extra source-page duplicates.'),
        engineBindings=dict(textureParameters={'BaseColor':'T_K01TopAftR2_BC','ORM':'T_K01TopAftR2_ORM'},
            scalars={'MetallicScale':1.0,'RoughnessScale':1.0},
            reference='Tools/Exterior417/material_adapter.py and Exterior417 native reload receipt; author material name M_K01Exterior maps to native M_K01_Surface'),
        reuse=dict(oldDeltaChecker=str(c.PACKAGE/'source/k9_check.py'),
            note='Adapt only the new texture/slot delta assertions; do not rerun frozen-package or whole-ship geometry audits.',
            currentMaterial=str(c.LAB/'Content/Exterior408/Materials/M_K01_Surface.uasset'),
            originalIndex=str(c.ROOT/'originals-for-claude.json'),
            originalIndexSha256=c.sha(c.ROOT/'originals-for-claude.json'),
            shadingProbe=str(c.ROOT/'shading-scope.json')),
        camera=dict(eyeUECm=[-3000,2100,1000],rotationDegrees=[-13.810273,-35.246130,0],horizontalFov=64,
            productionExposure='Keep unchanged; originals are the comparison baseline'),
        primaryDeliverable=['One candidate FBX and two 1K textures with editable source',
            'A compact material-binding/UV/changed-face map and source identities; reuse unchanged evidence',
            'At most one 720p CPU before/after pair, clearly marked as author preview, not Unreal verification',
            'One frozen package, hash list and short Chinese README listing limitations first'],
        backupDeliverable='In the same package, check unselected faces, boundary colour/roughness transition and downsampled readability. No separate research/render package.',
        acceptance=['Same silhouette and geometry, only specified face UV/material changes',
            'A visible surface-hierarchy improvement at whole-ship distance in both engine resolutions',
            'No new bright seam, obvious tiling, moire or fake high-contrast detail',
            'One native import and focused four-frame engine comparison; no freight/repair re-test'],
        stopConditions=['If the scope needs geometry, normals, lighting, another region or larger textures: stop and report the concrete dependency',
            'One candidate; at most two low-cost internal trials. If normal-distance benefit is absent, report and stop',
            'No long animation; use existing background CPU budget. Limit preview work to 10 minutes, reduce samples/resolution when needed, do not wait for a long render',
            'No need to rework the rejected R1 package or edit any existing package'],
        unrealVerified=False,gpuVerified=False,installed=False)
    cp=c.LAB/'Docs/ArtContracts/ART-K01-01-top-aft-r2-main422.json'
    assert not cp.exists(), 'Existing author contract retained'
    c.write(cp,contract)
    prompt=f'''先读 ArtRequests MAIN422、《美术资源与优化清单》和新契约 Docs/ArtContracts/ART-K01-01-top-aft-r2-main422.json。

本轮结论：candidate-top-aft-p0 的CPU/原生及两档同机位实拍已完成。技术正确，但正常整船视距只见轻微色调差，改善不足，不安装；R1收口，不继续调同一常量色块。没有作者阻断返修。四张原图与SHA在 {c.ROOT/'originals-for-claude.json'}，直接引用，不复制或改原图。

主要任务：同一区域的一份R2完整漆面贴图样段，另开 candidate-top-aft-r2。以已装右舷基底 candidate-starboard-hull-p0/fbx/part_02484.fbx（a98728f4…）开始，不带T1或被拒的T2 R1。范围仍是契约列出的398面；只改其UV0和材质索引，追加一个私有槽 mat_k01topaft_r2、一份 MI_K01TopAftR2，复用 M_K01_Surface 母材质。贴图仅两张1024：BC（sRGB）、ORM（线性，AO/粗糙/金属）。其余5槽和所有未选面保持，几何、轮廓、法线、切线、UV1、内饰、碰撞、门梯不变。没有法线、发光或透明贴图。

设计重点：在现有结构上形成正常整船视距看得见的漆层与粗糙度层次，保留灰白工业船的身份。边缘变化有真实结构依据，接界留安静过渡；不要统一变暗、用高光骗金属感、满铺脏污或细碎划痕，也不要画不存在的螺栓/通风口/投影。实拍中的三角感没有被证实是这398面的法线断裂，禁止借此全船重算法线。

备用项：同一包核对边界过渡、1K缩小后的可读性和未选面保护，旧几何/碰撞/来源报告直接引用。主任务做好后直接做这一项，不等待我再派，也不另出备用包。

最小交付：一个FBX、两张1K贴图、可编辑源、简短绑定/改动表、最多一组720p作者前后图、SHA与README。只做一次候选，内部最多两次低成本试做；预览遵守现有CPU预算、总计最多10分钟，必要时降样，不渲长片。超出范围就说明依赖并停；同视距无改善也停，不追求工作量。工程仍只做新增检查与两档整船对照，有收益才发布。

保持所有旧包、Unreal正式工程、Unity和存档不动。N374-01留到下一次实际UI交付，不单独出包。
'''
    (c.ROOT/'claude-prompt.txt').write_text(prompt,'utf-8')
    prior=c.read(c.ROOT/'review.json')
    prior.update(result='Review completed; R1 visual benefit insufficient, not installed',
        gpu=dict(executed=True,technicalPass=True,approved=False,newScreenshots=4,
                 receipt=str(c.ROOT/'isolated-visual-review.json')),
        pending=None,phaseClosed=True,desktopAndEditorIdentityUnchanged=True,
        authorNext=dict(contract=str(cp),sha256=c.sha(cp),scope='398-face R2 texture sample; one private 1K BC/ORM pair; one slot/MI'),
        backgroundTaskRunning=False)
    c.write(c.ROOT/'review.json',prior)
    c.write(c.LAB/'Docs/ArtContracts/ART-K01-01-top-aft-main422-review.json',prior)
    pending=c.read(c.ROOT/'pending-captures.json')
    pending.update(completed=True,closed=True,remainingCommands=[],result='All four captures complete; no approval to install R1',
                   review=str(c.ROOT/'isolated-visual-review.json'))
    c.write(c.ROOT/'pending-captures.json',pending)
    plan=c.read(c.ROOT/'review-plan.json')
    plan.update(completed=plan['completed']+['sameCamera7201080','visibleBenefitDecision'],pending=[],
                releaseRequired=False,reason='No sufficient visible benefit; MAIN421 retained')
    c.write(c.ROOT/'review-plan.json',plan)
    summary='''## MAIN422 · T2两档实拍完成，R1无足够收益收口（Codex，2026-11-10）

沿用已编译53360046…程序，无玩家游戏且连续20秒≤15%后完成720p/1080p同一尾部整船机位换前/换后，共4张。真实资产417→422、五槽绑定、相机/曝光/档状态相同；全部进程退出、隔离测试副本自动清理，无OS窗口/输入/个人档访问。前轮CPU与原生结果直接复用，没有重编译、重导入或货运维修回归。

**结论：技术通过，外观收益不足，不安装。** 正常整船视距仅轻微色调差，大面积发白与三角明暗感仍在，不以像素发生变化当作质量提升。R1不追加微调。桌面和编辑器保持MAIN421，程序/模块/快捷方式SHA未变；Unity、存档、冻结包不动。原图索引 `Exterior422/originals-for-claude.json`、人工结论 `isolated-visual-review.json`、总回执 `review.json`。这是隔离完整游戏定机位实拍，不是人工航行或普通发布验收。

原因定位只新增398面局部法线检查：552条内部共边没有>1°角点法线断裂；不能把整船可见三角感写成已证实的坏法线，也不授权重算全船法线。一次系统consent中止的旧构建证据保留、来源未明，不以本次顺利实拍倒推来源；本次两档没有触发该门禁。

**给Claude（已先在聊天告知）**：主任务转同398面R2完整漆面贴图样段，基底仍已装右舷a98728f4，不含T1/R1。允许一套1K BC/ORM、一个新增私有槽/MI，复用母材质；仅选面UV0/材质变化，几何/轮廓/法线/切线/UV1/五旧槽/其它面全部不变。用现有结构上的漆层与粗糙度层次解决正常视距平板感，不靠统一变暗、噪点污渍或假结构。备用同包接界/缩小可读性及未改面保护。契约 `Docs/ArtContracts/ART-K01-01-top-aft-r2-main422.json`；提示词 `Exterior422/claude-prompt.txt`。一次候选，内部最多两次低成本试做，无收益或需超范围即停；不渲长片、不重验旧包。N374-01仍并入下一次实际UI交付。

阶段已结束，无后台测试；本次未封普通包、不更新桌面。前轮120.2MiB缓存清理回执保留，本次临时客户端由驱动退出后清理，原图/失败证据/可复用程序保留。文档与工具待提交，既有未提交工作保留。

'''
    for p in (c.LAB/'Docs/ArtRequests.md',c.LAB.parent/'Starship-Interior/docs/并行开发.md'):
        s=p.read_text('utf-8-sig');a=s.index('## MAIN422 ·');b=s.index('## MAIN421 ·',a)
        p.write_text(s[:a]+summary+s[b:],'utf-8')
    p=c.LAB/'Docs/美术资源与优化清单.md';s=p.read_text('utf-8-sig')
    a=s.index('MAIN422：T2后段398面候选');b=s.index('\n\n',a)
    s=s[:a]+'''MAIN422：T2后段398面R1两档4张同机位实拍完成，技术正确但正常整船视距收益不足，不安装、不连环调色；桌面/编辑器保持MAIN421。下一主任务已在聊天告知：同398面R2完整漆面贴图样段，只允许一套1K BC/ORM、一个私有槽/MI，几何/轮廓不动；备用同包接界/缩小可读性检查。边界与停止条件以top-aft-r2-main422契约为准，不能据旧MAIN421/419条目重开R1。'''+s[b:]
    p.write_text(s,'utf-8')
    print(json.dumps(dict(task='MAIN422',images=4,technicalPass=True,visualApproved=False,desktop=421,
                         nextAuthorContract=str(cp)),ensure_ascii=False))


if __name__=='__main__':run()
