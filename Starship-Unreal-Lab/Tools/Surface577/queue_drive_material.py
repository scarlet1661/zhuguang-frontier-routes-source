"""Scope the untouched drive casings; keep the completed hull task closed."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
from diagnose import L, A, E, read, write, ref, sha, module

sys.path.insert(0, str(L / 'Tools/Workflow'))
import shared_markdown as md


def main():
    root = A / 'ART-K01-01-exterior-refinement-v1'
    contract = L / 'Docs/ArtContracts/ART-K01-01-drive-material-main577.json'
    assert not contract.exists(), 'Inspect existing dispatch; do not dispatch twice.'
    assert not (root / 'candidate-drive-material-p3').exists()
    source = L / 'SourceData/FBX/batch_013.fbx'
    parser = root / 'candidate-starboard-hull-p0/source/k1_fbx.py'
    f = module('drive_scope577_fbx', parser)
    ids = ('part_02511', 'part_02512')
    meshes = f.batch_models(source, set(ids))
    manifest = read(L / 'SourceData/import-manifest.json')
    rows = {r['id']: r for r in manifest['parts'] if r['id'] in ids}
    scope = []
    for pid in ids:
        m, row = meshes[pid], rows[pid]
        assert m['slots'] == ['mat_0240', 'mat_0238', 'mat_0243']
        assert len(f.triangles(m)) == 1728 and len(m['V']) == 1604
        assert list(m['UV']) == ['UVMap', 'SourceProjection']
        asset = L / ('Content/Wayfarer/Meshes/batch_013_' + pid + '.uasset')
        scope.append(dict(id=pid, name=row['name'], sourceModel=pid,
            native=ref(asset), nativeAsset='/Game/Wayfarer/Meshes/batch_013_' + pid,
            triangles=1728, vertices=1604, slots=m['slots'],
            trianglesBySlot=np.bincount(m['mat']).tolist(),
            originShipCm=row['origin'], boundsMinShipCm=row['boundsMin'],
            boundsMaxShipCm=row['boundsMax'], sourceLcl=m['lcl'], uvLayers=list(m['UV'])))
    originals = read(E / 'originals-panels-for-claude.json')
    # Actual r7 ordinary images, not the earlier author rendering or r6 diagnostic.
    images = []
    for height in (720, 1080):
        for view in ('rear', 'oblique'):
            path = E / f'terminal-r7/shipping/{height}/panels-{view}-after.png'
            rows_image = [x for x in originals['images'] if Path(x['path']) == path]
            assert len(rows_image) == 1 and rows_image[0]['sha256'] == sha(path)
            images.append(dict(ref(path), height=height, view=view, type='ordinary Shipping MAIN577 r7 baseline'))
    materials = [r for r in manifest['materials'] if r['id'] in meshes[ids[0]]['slots']]
    installed = read(E / 'desktop-installation-r7.json')
    sources = [source, parser, L/'SourceData/import-manifest.json',
        E/'originals-panels-for-claude.json', E/'desktop-installation-r7.json',
        E/'material-scope-review.json',
        E/'large-panels/corrected/part_02484.fbx',
        L/'Content/Exterior408/Materials/M_K01_Surface.uasset',
        L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']
    for n in ('0240', '0238', '0243'):
        sources.append(L/f'Content/Wayfarer/Materials/Instances/MI_mat_{n}.uasset')
    for n in ('000', '007', '008'):
        sources.append(L/f'SourceData/Textures/tex_{n}.png')
    cameras = dict(rear=dict(eyeCm=[-3000,2100,1000],
        targetCm=[-87.6000028336739,42.01416347560257,123.39310599491], horizontalFov=64),
        oblique=dict(eyeCm=[1147.504000113347,2286.319433460976,879.0642757602036],
        targetCm=[-87.6000028336739,42.01416347560257,123.39310599491], horizontalFov=76))
    c = dict(task='MAIN577-drive-material', parentGoal='MAIN577', status='author-ready',
        problem='The remaining whole-ship material hierarchy is weak. This is a new casing surface sample, not an established import defect or another hull-panel attempt.',
        target='At the fixed rear whole-ship view, distinguish coated casing, metal retaining rings and dark heat-protection band through coherent material response.',
        sources=[ref(p) for p in sources], meshes=scope,
        observed='In r7 the broad casing rings read as similar smooth grey bands. Existing three material roles already exist; improve their legibility rather than claim they share one shader response.',
        sourceMaterialDefinitions=materials,
        sourceTransform='UE ship cm = raw FBX vertices in metres * (100,-100,100) + manifest origin. Preserve original local node transforms, do not apply the origin twice.',
        output=dict(root=str(root), source='source-drive-material-p3', candidate='candidate-drive-material-p3'),
        main=dict(allowed=['UV0 / UVMap UV and UVIndex arrays on the two specified parts; matching tangents may be recalculated.',
            'One shared atlas, at most 1024x1024 BaseColor and 1024x1024 ORM, opaque. Up to three private MI using /Game/Exterior408/Materials/M_K01_Surface.',
            'Roles stay attached to existing structural bands. Keep quiet coated areas, controlled steel highlights and a darker heat band. Broad functional distinction takes precedence over small wear.'],
            protected=['Vertices, index winding, normals, UV1 SourceProjection, material names/order/face assignment, pivot, transform and bounds.',
                'part_02513/02514 cores, part_02515/02516 nozzles, plugs/struts, plume/lighting/emission/heat-colour response.',
                'Completed part_02484 panels and identity artwork, both shoulders/cowls, doors, interiors, gameplay/query/collision.',
                'All shared MI, existing texture pages, current desktop, Unity, personal saves and frozen author packages.'],
            importSettings='Isolated /Game/Wayfarer/Inspection577/K01DriveMaterials. Import Normals, no automatic material/collision creation; retain original three slots.',
            textureConvention=dict(BaseColor='sRGB / Default BC1', ORM='linear / Masks; R AO, G roughness, B metallic',
                normal='No normal texture in this task; existing parent has no normal input.',
                controls='MetallicScale=1, RoughnessScale=1. Coated surfaces nonmetal. Do not lighten the whole object, change exposure, add emission or fake edges in colour.'),
            budget=dict(replacementMeshes=2, totalTriangles=3456, addedTriangles=0,
                maxTextures=2, maxTextureDimension=1024, maxPrivateInstances=3, estimatedBC1BC3MipMiB=1.3334),
            minimumDelivery=['Two standalone FBX with correct original source model names; explicit difference whitelist.',
                'Texture files and per-slot private bindings, editable source, source/candidate SHA and rollback.',
                'One 720p rear whole-ship before/after pair under the same environment/exposure; no enlarged crop as benefit evidence.',
                'UV gutters, mip/bleed risks and genuine unchanged arrays reported accurately. Three verification flags false.']),
        cameras=cameras, baselines=images, executableSha256=installed['executableSha256'],
        baselineUse='Use the current r7 visual assembly; the corrected panel FBX is an engineering copy. Do not use the author original with reversed return faces. Existing images remain baseline evidence, not new captures.',
        backup=dict(target='Read-only scope of the large central grey tail panel between the engines in the same rear frame.',
            source='Current corrected part_02484 FBX plus original batch_013 and source manifest; identify the hit part and faces, do not assume a radiator.',
            minimum='One face/slot/source-SHA table and a diagram using existing geometry/evidence; state whether it is a closure panel, structure, or unknown. If justified, propose one bounded silhouette-preserving treatment.',
            boundaries='No mesh, texture, material, collision, lighting change or additional rendering. Do not reopen the completed starboard upper panels.',
            stop='If no observable normal-view issue or the functional role is unknown, report it and stop; no invented hardware.'),
        acceptance=['Rear 720/1080 ordinary same-camera/exposure shows a useful material distinction without a zoom.',
            'Coating stays coating; metal highlights do not become a uniformly bright toy ring; no pixel noise or atlas seams.',
            'Exact original geometry/slots/query and other ship resources maintained. No full cargo/nav/save regression for UV/material-only changes.',
            'Native import/reopen and two-resolution visual review required before install. Source assumptions and CPU previews are not GPU evidence.'],
        limits=dict(attemptsMax=2, noLongClips=True,
            stop='At most two meaningful versions. Stop if no normal-size benefit; no larger scope or deliberate extra grime to manufacture success.',
            installed=False, unrealVerified=False, gpuVerified=False,
            frozenPackageChanges=False, personalSaveAccess=False, unityChanges=False))
    write(contract,c)
    write(E/'drive-material-scope.json',dict(contract=ref(contract),meshes=scope,
        sources=[ref(source),ref(parser)], geometryReadOnly=True, nativeOrGpuExecuted=False))
    prompt='''继续 MAIN577，先读 Docs/ArtContracts/ART-K01-01-drive-material-main577.json。旧大块面已收口，别返修或重包。
主项只做 part_02511/02512 两件发动机外露机匣材料，每件1728三角，mat_0240/0238/0243三槽不变。只准UV0及匹配切线变化；几何/法线/UV1/轴心/机构不改。最多一套1024 BC/ORM和三个私有MI，复用M_K01_Surface。让涂装壳、金属固定环、防热带在契约后斜整船视距可区分，不靠脏点、发光、加亮边或改曝光；核心、喷口热变色、尾焰与已验船壳保持。
source-drive-material-p3 → candidate-drive-material-p3。最多两次，先一组720 CPU同位前后对照，正常大小无收益即停；原生两档和发布由工程完成。各源SHA、r7原图与相机已写入契约。
备用只读：同一后斜画面双发动机之间的中央灰板，查确切源面/槽/连接及用途依据，交范围图；有明确用途再提保轮廓局部方案，不建模、不改图、不新渲染，不虚构设备。
保持所有冻结包和作者标记false。不要重做已完成的主壳/动力肩/发动机罩，不把CPU对照写成实机通过。
'''
    (E/'claude-drive-material.txt').write_bytes(prompt.encode('utf8'))
    block='''MAIN577 工程补充 N577-19：r7发布及大块面局部已收口，未复验已通过图。已先在聊天给Claude下一完整样段提示词：只做双发动机外露机匣part_02511/02512的材料分层；源逐数组盘点每件1728三角/1604顶点，三槽面数360/1080/288，两层UV。现有三个材料角色已存在，不把观感不足说成错绑，也不改喷口/核心/尾焰、动力肩折面或主壳。

新契约ART-K01-01-drive-material-main577.json锁定两件UV0/匹配切线，零增面、一套最多1024 BC/ORM、最多三私有实例，复用M_K01_Surface。以r7后斜整船原图/同机位检验涂装、固定环金属与防热带的区别；最多两试，无正常视距收益停止。备用只读定位尾部中央灰板源面与用途，给下一范围依据，不建模/不追加渲染。本次是新机匣范围，不是旧板面第三次尝试。

原生资料准备与作者制作可独立推进；未导入新候选、未改游戏材质、未占GPU或重封包，桌面仍MAIN577 r7。证据Surface577/drive-material-scope.json，完整提示词claude-drive-material.txt。个人档不访问，Unity与冻结包保持。
'''
    for p in (L/'Docs/ArtRequests.md',A.parents[1]/'docs/并行开发.md'):
        md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',
                         block,identity='MAIN577 工程补充 N577-19：')
        raw=p.read_bytes();s=raw.decode('utf8')
        old=next(x for x in s.splitlines() if x.startswith('**当前有效状态（N577-18'))
        new='**当前有效状态（N577-19，2026-11-16）**：桌面MAIN577 r7与已验宽收边保持。下一作者主项已签发：两件发动机外露机匣UV/材料分层，零增面、最多1024 BC/ORM；备用只读核尾部中央灰板用途和范围。旧板面额度已收口，不再重做。整个正常视距质感目标仍进行中。下方旧记录按时序保留。'
        assert s.count(old)==1
        md.atomic_write(p,md.crlf(s.replace(old,new,1)),expected=raw)
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf8')
    old=next(x for x in s.splitlines() if x.startswith('| 2 | 红隼正常游玩'))
    new=old[:-1].rstrip()+'；N577-19新范围：两件外露机匣UV/材料，零增面，不动已验主壳/肩/罩，作者最多两试 |'
    md.atomic_write(p,md.crlf(s.replace(old,new,1)),expected=raw)
    print(dict(contract=ref(contract),parts=ids,desktopUnchanged=True))


if __name__ == '__main__':
    main()
