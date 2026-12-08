"""Bound the unworked K01 nose surface from existing source and ordinary frames."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior/artifacts/gameplay-art'
E = L / 'Automation/Evidence/CockpitSurface587'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def read(p):
    b = p.read_bytes()
    return json.loads(b.decode('utf-16' if b.startswith(b'\xff\xfe') else 'utf-8-sig'))


def ref(p):
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def write(p, value):
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def main():
    contract = L / 'Docs/ArtContracts/ART-K01-01-nose-surface-main587.json'
    assert not contract.exists(), 'Read the existing contract instead of issuing it twice'
    E.mkdir(parents=True, exist_ok=True)
    root = A / 'ART-K01-01-exterior-refinement-v1'
    parser = root / 'candidate-starboard-hull-p0/source/k1_fbx.py'
    spec = importlib.util.spec_from_file_location('nose587_fbx', parser)
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    source = L / 'SourceData/FBX/batch_013.fbx'
    ids = ('part_02460', 'part_02461', 'part_02462')
    models = fbx.batch_models(str(source), wanted=set(ids))
    manifest = {p['id']: p for p in read(L / 'SourceData/import-manifest.json')['parts']}
    rows = []
    for id_, expected, count in zip(ids, (725, 20, 808), (177, 14, 447)):
        m = models[id_]
        assert np.all(m['sizes'] == 3) and len(m['starts']) == expected
        assert m['slots'] == ['mat_0239', 'mat_0237']
        tri = m['V'][m['corners'][fbx.triangles(m)]] * [100, -100, 100] + manifest[id_]['origin']
        allowed = np.flatnonzero((tri[:, :, 0].min(1) >= 920 - 1e-3) & (tri[:, :, 2].max(1) <= 135 + 1e-3))
        assert len(allowed) == count
        rows.append(dict(id=id_, triangles=expected, vertices=len(m['V']), slots=m['slots'],
            uvLayers=list(m['UV']), originCm=manifest[id_]['origin'],
            native=ref(L / f'Content/Wayfarer/Meshes/batch_013_{id_}.uasset'),
            allowedSourcePolygons=allowed.tolist(), allowedMaximumTriangles=len(allowed),
            selectedBoundsCm=[tri[allowed].min((0, 1)).tolist(), tri[allowed].max((0, 1)).tolist()]))
    images = read(L / 'Automation/Evidence/RockMain583/originals-for-claude.json')['images']
    images = [r for r in images if r['state'] == 'near-exterior-after']
    assert len(images) == 2
    for image in images:
        assert ref(Path(image['path']))['sha256'] == image['sha256']
    cameras = []
    for h in (720, 1080):
        p = L / f'Automation/Evidence/RockMain583/terminal/shipping/{h}/phase-108.json'
        sample = read(p)['presentationMetrics']['samples'][1]
        cameras.append(dict(height=h, source=ref(p), **{k: sample[k] for k in ('camera', 'rotation', 'fov', 'exposure', 'siteRoot')}))
    q = dict(task='MAIN587', parentGoal='MAIN577', status='author-ready',
        problem='Normal whole-ship front view: the quiet light nose below the windshield has weak separation from its dark edge. This is a material-design candidate, not a demonstrated import defect.',
        sources=[ref(source), ref(parser), ref(L / 'SourceData/import-manifest.json'),
            ref(L / 'Content/Exterior408/Materials/M_K01_Surface.uasset'),
            ref(L / 'Content/Wayfarer/Materials/Instances/MI_mat_0239.uasset'),
            ref(L / 'Content/Wayfarer/Materials/Instances/MI_mat_0237.uasset'),
            ref(L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerExteriorPresentation411.h')],
        conversion='UE cm = source-local metres * (100,-100,100) + per-part manifest origin; exactly once.',
        parts=rows, allowedDomain='Only listed source polygons; all corners X >= 920 cm and Z <= 135 cm. Author may use a smaller subset. Visible cabin-side faces must retain original material and UV0.',
        target='At the unchanged normal front whole-ship distance, clearly read coated nose and its existing dark edging as a coherent manufactured assembly, without a uniformly brighter ship or added dirt.',
        baselineImages=images, cameras=cameras,
        baselineNote='MAIN584 installed ordinary frames. MAIN586 changed environmental rocks only and was rejected; use the installed 584 background and no rejected material.',
        allowed=['UV0 and matching tangents/binormals on listed polygons only.',
            'Append one mat_k01nose slot after the original two slots in each changed part; only selected changed polygons may use it. Original two slots and all other face assignments remain exact.',
            'At most one shared 1024 BC/ORM pair and one private MI under /Game/Exterior408/Materials/M_K01_Surface. Opaque, no Normal or Emission texture. Metallic/Roughness scales neutral; material roles in the maps.',
            'Use existing physical joins for broad, restrained material zoning; coated surfaces nonmetal. No new part functions or pretend access hatches.'],
        protected=['All positions, indices, winding, per-corner normals, UV1, nodes, pivots, bounds, collision and silhouette.',
            'All unlisted polygons, original two slots, shared textures/instances, interiors, glass, canopy seals, accepted part_01838 struts and existing markings.',
            'Completed main hull/upper panels, shoulders, engine covers and stern face; do not reopen their attempts.',
            'Cockpit-visible part_02460 bright rim identified in MAIN379: keep its original UV/material. Seat UE(725,0,187), horizontal FOV76 and yaw0/+30/-30 used only as source visibility protection, not new render requests.',
            'Lighting, reflections, exposure, gameplay, saves, Unity and all frozen packages.'],
        style=['Quiet coating field, existing dark surround and restrained edge material response.',
            'No fake bevel highlights/shadows, seam decals pretending new geometry, screw fields, dense wear or enlarged unrelated labels.',
            'Do not copy commercial reference meshes, textures, branding or panel patterns.'],
        minimumDelivery=['Only changed single-part FBX, texture pair, editable sources, exact per-corner and per-face whitelist, binding/rollback table.',
            'One same-pose/same-exposure normal-size 720p whole-ship CPU before/after pair. Explain native-shader approximations; no enlarged beauty close-up as acceptance.',
            'Source visibility protection for the cabin rim and unchanged existing labels. If the permitted surface is not visible or cannot improve normal view, report and stop before packaging.'],
        acceptance=['Engineering isolated import/reopen for changed UV/materials only; total source triangles725/20/808 and original slots stay correct.',
            'Ordinary720 normal-view improvement required before1080 and install. No mip seams, disproportionate dark stripe or cabin-visible regression.',
            'Reuse unaffected geometry/collision/gameplay checks. No new geometry or full-flight repeated testing.'],
        budget=dict(newTriangles=0, textureMaxSize=1024, textures=2, privateMI=1, attemptsMax=2),
        output=dict(root=str(root), source='source-nose-surface-p5', candidate='candidate-nose-surface-p5'),
        backup=dict(task='Read-only exterior window-frame ownership and possible visible join gap',
            scope='Only adjacency of part_02460/02461/02462 to part_01838/01839 and glass01821/01822/01823. Reuse MAIN379/381 rim evidence and Surface577/material-scope-review.json.',
            deliverable='One short table: actual component/slot, visible location in existing ordinary images, whether a specific unresolved join defect is evidenced. If none, say none.',
            forbidden='No rerender, model, glass-reflection tuning, repeat import, or reopening accepted struts. No claims based on bounding boxes alone.'),
        reference=dict(case='Cutter historical local study, principles only', image=ref(L.parent / 'StarCitizen-Ship-Study/evidence/front.png'),
            observed='Quiet dark fields separated by broad coating borders around existing structure; material density concentrated at joins.',
            application='Keep K01 silhouette and two existing roles, use clear broad zoning at its own nose joins.',
            limitation='Approximate study shader has known red-glass error; not a colour target and no commercial asset enters game.'),
        stop='At most two meaningful tries. No normal-distance gain: stop, no third version or arbitrary scope growth.',
        installed=False, unrealVerified=False, gpuVerified=False)
    write(contract, q)
    write(E / 'scope.json', dict(parts=rows, zeroGeometryChange=True, baselines=images, cameras=cameras, contract=ref(contract)))
    prompt = '''先读ArtRequests MAIN587、《玩家界面文案必读》和《美术资源与优化清单》，按ART-K01-01-nose-surface-main587.json制作。

主项：红隼船首外表面材料样段。源batch_013的part_02460/02461/02462，只限契约列出的177/14/447个源多边形（最多638面，全部角点X>=920、Z<=135cm），可以缩小，不可扩大。几何、轮廓、法线、UV1、轴心、碰撞不变；内饰/玻璃/密封/已验窗柱与已有标识保护。驾驶位能看到的02460亮边保留原UV与材质。

按现有接合区分安静涂装与深色收边，不造假检修口、假高光或密集脏点。只改所列面UV0/TBN及材质归属，保留两槽后追加mat_k01nose；最多一套1024 BC/ORM和一个私有MI，复用M_K01_Surface，无新法线图/发光。基线MAIN584普通前斜整船两档原图及相机在契约，MAIN586拒装候选不是基线。先一组720CPU同位前后图；无正常视距收益停止，最多两次，不以放大/像素计数替代目视收益。

交FBX、贴图、可编辑源、逐角点/面变化表、绑定回退和座舱亮边保护证据。新源source-nose-surface-p5，候选candidate-nose-surface-p5；不改共享件、Unreal、Unity、存档或冻结包，作者三个标记false。

独立备用：只读相邻外窗框的可见范围及接合，复用MAIN379/381和material-scope-review，不重渲、不重做窗柱、不重试玻璃反射；最多一页归属/可见位置/确有缺口表，没有证实问题就写无。

MAIN585环境复用749c95cc已完成720普通对照，收益不足停止不装；无需返修、重渲、重包，原图RockEnvironment585/originals-for-claude.json，回执ART-WORLD-14-environment-main586-review.json。
'''
    (E / 'claude-prompt.txt').write_bytes(prompt.encode('utf-8'))
    block = '''## MAIN587 · 红隼船首未处理面域的材料样段（Codex，2026-11-16）

MAIN586环境复用普通720收益不足已拒装，生产选择器恢复，桌面MAIN584保持。下一阶段依据MAIN584普通前斜整船图中风挡下方的平涂鼻部；已在聊天先给完整Claude主备提示词，不重开已收口主壳/动力肩/尾板。

主项仅batch_013的part_02460/02461/02462中源面177/14/447（最大638面；每角点X>=920、Z<=135cm），全件725/20/808三角保持，零增面。只UV0/TBN及末尾私有槽，原两槽/其它面/UV1/内饰/玻璃/座舱可见亮边/标识保护；最多1024 BC/ORM一套、一私有MI。具体面ID、源/原生SHA、两档普通基线和相机见ART-K01-01-nose-surface-main587.json及CockpitSurface587/scope.json。按已有结构分涂装/深色收边，不造假机械/高光/碎磨损。

作者source-nose-surface-p5/candidate-nose-surface-p5；一组720CPU前后、最多两试无收益即停。备用只读相邻外窗框归属与真实可见接合缺口，最多一页，不渲染、不新建件、不重试已停玻璃。当前派工不等于已开工。工程待冻结后只验新增UV/材料风险，普通720有收益才1080和桌面；不重复无关玩法。MAIN577整体目标保持，个人档/Unity/冻结包不动。

'''
    for path in (L / 'Docs/ArtRequests.md', L.parent / 'Starship-Interior/docs/并行开发.md'):
        md.insert_before(path, '## MAIN586 · 环境岩体复用普通验收', block, identity='## MAIN587 · 红隼船首未处理面域的材料样段')
    path = L / 'Docs/美术资源与优化清单.md'
    raw = path.read_bytes()
    old = '机匣仍拒装，整体目标未完成 |'
    new = '机匣仍拒装。MAIN587新范围为未处理船首02460/461/462的638面UV/材料，零几何，源/原图/保护范围齐全，待作者；整体目标未完成 |'
    assert raw.count(old.encode()) == 1
    md.atomic_write(path, raw.replace(old.encode(), new.encode(), 1), expected=raw)
    write(E / 'progress.json', dict(task='MAIN587', parentGoal='MAIN577', status='awaiting-author-candidate',
        authorStarted=False, runtimeChanged=False, desktopVersion=584, noProgressTurns=0,
        currentGoalTurn='progress: MAIN586 rejected on actual720 evidence and reverted; new unworked nose source domain measured and MAIN587 bounded contract issued',
        next='Read frozen source-nose-surface-p5/candidate-nose-surface-p5 handoff when delivered. Do not repeat MAIN585/586 or previous rejected scopes.'))
    print(dict(contract=ref(contract), maximumFaceCount=sum(r['allowedMaximumTriangles'] for r in rows), newGeometry=0))


if __name__ == '__main__':
    main()
