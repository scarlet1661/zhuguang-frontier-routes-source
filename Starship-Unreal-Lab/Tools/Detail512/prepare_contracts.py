"""Pin P18's remaining hull work and the final boarding/loading batch."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];ROOT=L.parent
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
E=L/'Automation/Evidence/Detail512'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Session370.capture import read,write,sha
from Workflow import handoff
from Workflow.shared_markdown import insert_before

def ref(p):return dict(path=str(p),sha256=sha(p))

def main():
    p=P/'candidate-p18-hull-nozzles'; h=read(P/'handoff-main511.json')
    assert h['deliver']['sha256sums']=='182b819d1df01f2ab5118e7346eca7dcdeaffb4eba343f7279eae78f466fb4ab'
    handoff.verify(p,h['deliver']['sha256sums'])
    a=L/'Docs/ArtContracts/ART-SHIP-C03-hull-refinement-main512.json'
    b=L/'Docs/ArtContracts/ART-SHIP-C03-boarding-loading-detail-main512.json'
    assert not a.exists() and not b.exists()
    first=read(L/'Docs/ArtContracts/ART-SHIP-C03-hull-nozzles-main511.json')
    source=p/'fbx/SM_C03_Hull.fbx';assert sha(source)==h['mesh']['sha256']
    hull=dict(task='MAIN512',phase=3,kind='second and final bounded P18 design attempt',
        reason='Rear nozzle/tail refinement is visible in CPU previews, but the main hull remains unchanged. The previous 0.5 cm skin restriction cannot deliver the full approved main-hull objective at normal whole-ship distance.',
        source=ref(source),partMap=ref(p/'data/part-map.json'),priorContract=ref(L/'Docs/ArtContracts/ART-SHIP-C03-hull-nozzles-main511.json'),
        editablePieces=['hull_shell_coat','hull_shell_dark','hull_shell_insulation'],
        preserve='All seven P18 rebuilt pieces, other Hull components, original overall silhouette and outer section/rim vertices, apertures, doors, interior, mechanisms, collision and P10 plume mapping.',
        structure='Two or three coherent large-scale shell/shoulder/service-cover junctions, not a field of detail lines. Recess or bevel inward up to 8 cm, never add external volume. Middle-body surfaces are now allowed; the prior X <= -900 or >=600 restriction is superseded for these three named pieces.',
        apertureProtectionCm=8,apertureRule='Keep aperture boundary vertices and all skin within 8 cm of any window, cargo, airlock or landing-gear opening unchanged. Preserve original outer sectional silhouette vertices. Report exact edited face ranges and protected-border checks.',
        materials='Reuse installed P7-r1 BC/ORM, P7 Normal and original four slots/order. Existing darker slot may be used on new recess walls only. No new textures, instances, emission, lighting/exposure or broad colour changes.',
        sourceTriangles=5456,originalP7Triangles=4250,phaseTotalNetLimit=8000,priorGoalNet=4250,goalNetLimit=30000,
        preview=dict(views=[first['views'][0]],maxPairs=1,height=720,sameLightsAndMaterials=True,reuseRear='Protect P18 nozzle/tail geometry by identity; no duplicate rear render required.'),
        attempt=2,maxAttempts=2,stop='If main-hull structure is still not distinguishable at the fixed normal front-oblique distance, report no benefit and stop. No third attempt and no claim that nozzle benefit proves hull completion.',
        delivery=dict(source='source-p18-hull-nozzles-r1',package='candidate-p18-hull-nozzles-r1',
            minimum=['one Hull FBX','editable source','edited/protected face map','original silhouette and aperture protection','material/UV reuse','one 720p front before/after pair','rollback and checks/SHA256SUMS']),
        next='After this bounded delivery, proceed directly to the independent phase-4 MAIN512 contract; do not wait for GPU.',
        flags=dict(installed=False,unrealVerified=False,gpuVerified=False))
    scope=p/'backup/boarding-loading-scope.json';s=read(scope)
    binding=L/'Content/Vessels/C03/bindings.json';runtime=read(binding)
    installed={r['id']:r for r in runtime['scene']['meshes']}
    sources=[]
    for name,row in s['parts'].items():
        f=ROOT/row['sourceFbx']['path'];u=ROOT/row['installed']['uasset']
        assert sha(f)==row['sourceFbx']['sha256'] and sha(u)==row['installed']['sha256'],name
        assert installed[name]['path'].split('.')[0]==row['installed']['unrealPath'].split('.')[0],name
        sources.append(dict(name=name,source=ref(f),installed=ref(u),runtimeBinding=installed[name],
            baselineTriangles=row['triangles'],slots=row['slots'],boundsUECm=row['boundsUECm']))
    assert len(sources)==15
    light=L/'Automation/Evidence/Loading493/originals-for-claude.json';assert light.exists()
    boarding=dict(task='MAIN512',phase=4,goal='Complete the visible boarding and loading machinery as coherent constructed objects, retaining the present ramp and mechanism behaviour.',
        proposal=ref(scope),runtimeBinding=ref(binding),sources=sources,
        main=['Airlock ramp side cheeks and edge/nose bevels, retaining the walk surface and 38-degree ramp.',
              'Lift slab edges, existing flap hinge-line knuckles and mounting transitions.',
              'Existing scissor arms/rails/sliders: readable channel sections and pin bosses within the original allowed swept space. Preserve all pivot centres and parent transforms.'],
        movingBaseline=s['movingParentTransforms'],
        geometryLimits=dict(netAddedLOD0=4500,totalGoal=30000,shape='No growth beyond existing moving-part envelope/approved channel space. No new detached pieces or mechanism nodes.',
            protected='Every walk/carrying surface height and outline, ramp tips/sill, existing collision, material slots/order, hull/interior, cargo/robot corridors and transfer timing unchanged.',
            clearance='New geometry must not create penetration or reduce a pre-existing positive clearance below 0.5 cm. Intended hinge/pin mating is explicitly listed. Existing frozen intersections are a baseline observation, not permission to worsen them.'),
        sweep='Compare changed geometry against unchanged hull/liner/deck, doors, platform/ramps and neighbouring moving parts throughout the existing t schedule, including stage boundaries. Use old swept-volume containment or a justified interpolation/error bound; label finite sampled evidence honestly. Do not rerun unrelated fixed machinery.',
        materials='Reuse P13 stairs, P14 lift and existing shared support MI. No new atlas, instance, light, text, emission or cosmetic dirt.',
        closedIssues=dict(activeTreads='Closed by user option D; never reopen.',deckLighting='E484-01 closed by MAIN493 and installed with MAIN494. Use current two loading lights; do not reopen lighting or brighten textures.',lightingEvidence=ref(light)),
        views=[dict(name='boarding',eye=[160,1440,-90],target=[160,540,15],horizontalFov=76),
               dict(name='lift-ground',eye=[-480,-1110,-100],target=[-770,-620,-140],horizontalFov=76),
               dict(name='lift-deck',eye=[-530,-220,228.5],pitch=-29.73,yaw=-154.40,horizontalFov=76)],
        preview='Up to three 720p before/after pairs in current normal-view lighting; no long clips or close-up-only approval. At most two design attempts total.',
        delivery=dict(source='source-p19-boarding-loading-detail',package='candidate-p19-boarding-loading-detail',
            minimum=['only changed FBX files, one coherent batch','editable source','changed/protected face maps','t-driven mounting/sweep evidence','unchanged walk surfaces and transforms','reuse/material binding/rollback by path and SHA','normal-view comparisons and SHA256SUMS']),
        backup='Same-package replacement and rollback index, per-piece parent and material ownership; no additional rendered resource or separate package.',
        stop='Do not fill polygon budget. If a proposed component has no normal-view benefit after two attempts, stop that proposal and give exact evidence. Preserve the full boarding/loading goal rather than passing a close-up-only substitute.',
        flags=dict(installed=False,unrealVerified=False,gpuVerified=False))
    write(a,hull);write(b,boarding)
    write(E/'author-dispatch.json',dict(task='MAIN512',previousTurn='progress: P16/P17 published MAIN511',
        p18Identity=ref(p/'SHA256SUMS.txt'),p18VisualAssessment='CPU rear improvement visible, front/main hull not yet achieved; not installed or GPU accepted.',contracts=[ref(a),ref(b)],
        noRepeatedP16P17Checks=True,personalSaveAccessed=False))
    block='''## MAIN512 · P18已交，补齐主壳结构；第四批登船装卸可连续开工（Codex，2026-11-14）

P18 candidate-p18-hull-nozzles（182b819d…，+1206，累计4250）身份已核、四张CPU整船对照已审：喷口/尾板可辨，主船壳和前斜视图几乎未变。旧0.5cm蒙皮约束不足以实现用户完整主壳目标；不把喷口收益当主壳完成，不做即将被增量替换的重复导入/封包。桌面仍已验MAIN511。

给Claude（完整提示词先发聊天）：按hull-refinement-main512做P18r1第二次且最后一次定向尝试。只动三块hull_shell，保留P18七件改造；允许两三处正常视距可辨的主壳/动力肩/检修覆盖件接合，向内≤8cm，原轮廓/截面点与开口周围8cm保持，原X范围限制取消。无外凸装甲、翼片、装饰管、提亮/污渍/新贴图，本批净增≤8000。只补前斜720一组，后部几何复用；仍无收益即停止，不第三次重渲。

随后直接按boarding-loading-detail-main512做第四批P19，15件现装源/SHA/父件均已锁定，仅交实际改件。坡道侧边、平台/坡边铰接、剪叉截面/销座组成一套可见精修，净增≤4500；保38度坡道、行走/承载面、枢轴与机构时序、碰撞和通道。复用P13/P14与原支承材质，三组720前后/最多两次；备项同包逐件绑定、回退与扫掠边界。旧E484-01照明已MAIN493关闭且安装，不重开；活动踏板仍用户选D关闭。P16/P17/P18及所有冻结包不动，不扩船站与玩法。工程复用已验前两批，等待P18r1/P19后只验新增风险。证据Detail512/author-dispatch.json。

'''
    for path in (L/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
        insert_before(path,'## MAIN511 · 驾驶舱P17已发布；',block,identity='## MAIN512 · P18已交，补齐主壳结构；')
    print('MAIN512: P18 final hull attempt and complete P19 contract written; 15 source identities pinned.')

if __name__=='__main__':main()
