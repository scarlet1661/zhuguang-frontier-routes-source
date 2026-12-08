"""Queue the measured second art stage; do not interrupt MAIN577 rock/worksite."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from diagnose import L, A, E, read, ref, sha, write
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def main():
    contract = L / 'Docs/ArtContracts/ART-K01-01-hard-surface-main577.json'
    assert not contract.exists()
    root = A / 'ART-K01-01-exterior-refinement-v1'
    package = root / 'candidate-starboard-hull-p0'
    source = package / 'fbx/part_02484.fbx'
    assert sha(source) == 'a98728f40414743b642ee266922dac18de3261861cc4ff7ee2690a99df03a959'
    installed = L / 'Content/Exterior417/Meshes/batch_013_part_02484.uasset'
    assert sha(installed) == '4643b9e64a67c1947aa061b935a141bbd3c9d71352e81f12cc95aa20f2c2dfae'
    scope = read(E / 'hull-scope.json')['components'][0]
    assert 4.96 < scope['areaM2'] < 4.98
    images = read(L / 'Automation/Evidence/Identity550/originals-for-claude.json')
    chosen = [r for r in images['images'] if r['height'] == 720 and r['state'].endswith('-after')]
    assert len(chosen) == 2
    for row in chosen:
        assert sha(Path(row['path'])) == row['sha256']
    identity = root / 'candidate-identity-p0'
    sources = [source, installed, package/'data/materials.json', package/'data/face-map.json',
               E/'hull-scope.json', E/'hull-panel-volume.json', E/'hull-native/read.json',
               L/'SourceData/import-manifest.json',
               identity/'data/changed-mask.png',
               L/'Content/Exterior417/Textures/T_K01StarboardHullFore_BC.uasset',
               L/'Automation/Evidence/Identity550/originals-for-claude.json',
               L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerIdentity550Audit.inl']
    c = dict(task='MAIN577-stage2', parentGoal='MAIN577',
        order='Queued: finish the existing MAIN577 mother-rock and worksite main/backup first. No interruption or repackage.',
        status='author-ready after current main/backup delivery',
        target='One coherent upper starboard fore-hull panel assembly, readable at normal whole-ship scale.',
        sources=[ref(p) for p in sources],
        output=dict(root=str(root), source='source-hard-surface-p1', candidate='candidate-hard-surface-p1'),
        main=dict(mesh=ref(source), installedAsset='/Game/Exterior417/Meshes/batch_013_part_02484',
            sourceTriangles=scope['sourceTriangles'], areaM2=scope['areaM2'],
            boundsShipCm=dict(min=scope['boundsMinCm'], max=scope['boundsMaxCm']),
            sourceTransform='UE ship cm = source vertex metres * (100,-100,100) + original manifest origin; preserve FBX node transform.',
            design='Use one panel perimeter/return and a few functional junctions, with actual plate depth and controlled planar normals. Keep quiet painted areas. No all-triangle faceting, screw fields, scratch noise or arbitrary decorative grooves.',
            geometry='Only the listed upper source faces. Lock boundary vertices and original silhouette. New geometry stays inside the old ship envelope; maximum inward depth 4 cm, subject to actual candidate-neighbour intersection checks. 5 cm preflight prisms were source-neighbour screening, not whole-volume or current runtime clearance approval.',
            protection=['Outside listed faces, preserve positions, UVs, normals, slots and winding corner by corner.',
                'Keep original perimeter and contacts with trim, seam backing, RCS mounts and cockpit frame. Do not move adjacent parts or interior.',
                'Keep MAIN550 K-01 text and ochre band on original UVs/locations. Do not reimport the pre-MAIN550 base-colour texture.',
                'Retain origin, pivot, five slot names/order, collision, mechanisms and lighting. No new protrusion.',
                'New bevel UVs may sample existing appropriate material islands; protect existing atlas gutters and text. No hidden overlap with glass or interior.'],
            resources=dict(maxReplacementMeshes=1, originalTriangles=6979, addedTrianglesMax=1200,
                           slotsMax=5, newTextures=0, newMaterials=0, sharedMaterialChanges=False),
            importSettings='Import Normals, no automatic materials/collision. Existing query remains. Isolated path /Game/Wayfarer/Inspection577/K01HardSurface/Meshes/.',
            delivery=['Editable source and one replacement FBX; source-to-candidate changed-face map.',
                      'Per-slot count, geometric envelope, affected-neighbour checks and unchanged-face comparison.',
                      'Replacement/rollback mapping; geometry-only source does not replace installed MAIN550 texture.',
                      'One 720p before/after at the existing oblique camera, with existing identity texture, lighting/exposure unchanged. Rear view only if it reveals a new risk.']),
        materials=dict(reuse=str(package/'data/materials.json'),
            private='/Game/Exterior417/Materials/MI_K01StarboardHullFore',
            keepOtherSlots=True, doNotTurnPaintMetallic=True,
            note='Current parent has no Normal input; this is a geometry sample, not a normal-map wiring task. No shared-parent change.'),
        cameras=dict(historicalImages=chosen,
            provenance='MAIN550 ordinary-client fixed whole-ship captures, reused as scope evidence; not a new MAIN577 acceptance.',
            oblique=dict(eyeCm=[1147.504000113347,2286.319433460976,879.0642757602036],
                         targetCm=[-87.6000028336739,42.01416347560257,123.39310599491], horizontalFov=76),
            rear=dict(eyeCm=[-3000,2100,1000], targetCm=[-87.6000028336739,42.01416347560257,123.39310599491],horizontalFov=64),
            caution='Do not use the MAIN577 rock view to claim hull benefit; it faces the other side. Normal orbit remains available; no camera/gameplay change.'),
        backup=dict(target='Read-only explanation of the engine-shoulder angular shading blocks visible in the same whole-ship images.',
            scope='Identify the precise installed part/source faces and whether visible boundaries are geometric planes, split normals or texture regions. No new mesh/texture, no lighting changes, no new render run.',
            minimum='One source-and-SHA table plus annotated engineering diagram using existing evidence; distinguish actual observation from source inference.',
            stop='If the boundary is intended geometry or cannot be shown as a normal-view defect, record that conclusion and stop. No remodelling accepted shoulder/cowl assets.'),
        acceptance=['At ordinary 720/1080 whole-ship scale, the panel reads as assembled plates rather than a smooth block.',
                    'Same camera/exposure, original outline, identity artwork and neighbouring/interior structures preserved.',
                    'No new gaps, penetrations, coplanar surfaces or visible mip bleed. No hidden-detail-only success claim.',
                    'Engineer imports/reopens in isolation, compares only new risk, and publishes only if actual ordinary-client appearance improves.'],
        limits=dict(attemptsMax=2, noLongClips=True, noBenefit='Stop with measured explanation. Do not enlarge scope or intensify dirt to manufacture a pass.',
                    personalSaveAccess=False, unityChanges=False, frozenPackageChanges=False,
                    installed=False, unrealVerified=False, gpuVerified=False))
    write(contract,c)
    prompt='''完成MAIN577现有母岩与设备接合主备后，再做第二阶段，不打断当前制作。先读ART-K01-01-hard-surface-main577.json。
主项：part_02484上部约4.97平方米的完整板面/收边样段。按契约sourceTriangles，保轮廓、边界、内饰、K-01字和赭带；只局部向内，最高4cm仍须查实际邻件，不把5cm棱柱筛查当全域净空。一个替换FBX，净增<=1200三角，原五槽和现装MAIN550贴图复用，零新贴图/材质。旧范围外逐角点保持。
备用只读：同两张整船原图里动力肩明暗硬分块的精确零件/面/法线或纹理来源，交表与示意，不改件、不新增渲染。
源码source-hard-surface-p1，冻结候选candidate-hard-surface-p1；保持所有旧包。主项最多两次，一组720整船同位对照先看收益；正常大小无收益就停，不放大细节充当改善，不渲长片。GPU、发布由工程完成。
'''
    (E/'claude-hull-queued.txt').write_bytes(prompt.encode('utf8'))
    write(E/'hull-queued.json',dict(contract=ref(contract), prompt=ref(E/'claude-hull-queued.txt'),
                                 currentMotherWorksiteScopeUnchanged=True, gameChanged=False))
    block='''MAIN577 工程补充 N577-04：已先在聊天告知并给出下一阶段提示词，排在当前母岩与设备接合两项之后。ART-K01-01-hard-surface-main577.json锁定右舷前壳part_02484上部约4.97平方米的连续板面；保外轮廓/边界/内饰/现装MAIN550字样与赭带，只局部向内最多4cm、仍需实际邻件核对；一个FBX净增<=1200三角，复用五槽/贴图，零新图/材质。不是全壳统一内凹或重涂。正常整船原图与机位来自Identity550，岩体实拍机位不能代替船壳收益图。

备用只读核同画面动力肩生硬明暗分块的确切来源，不改件、不新增渲染。完整提示词Surface577/claude-hull-queued.txt。完成当前主备后可直接开工；不改变已签发母岩契约、不要求重包或打断当前进程。每项最多两试，无正常视距收益即停。

原生导入脚本Tools/Surface577/import_main.py与native_main.py已准备，未执行：仍等冻结candidate-surface-p1及独立CPU通过记录。复用已装母岩500cm私有自阴影偏置，原阴影仍开启；新几何须实拍。没有新GPU通过或桌面更新，个人档/Unity/冻结包不动。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,
                         identity='MAIN577 工程补充 N577-04：')
    print(sha(contract))


if __name__ == '__main__':
    main()
