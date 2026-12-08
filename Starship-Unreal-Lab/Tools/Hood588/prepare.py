"""Dispatch a complete, previously unworked hood surface; no runtime or asset edits."""
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md
from Hood588.measure import load, ref, raycast

E = L / 'Automation/Evidence/Hood588'
A = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def backing_probe(measurement):
    spec = importlib.util.spec_from_file_location('hood588_source', measurement['parser']['path'])
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    parts = {p['id']: p for p in load(L / 'SourceData/import-manifest.json')['parts']}
    lo, hi = np.array(measurement['boundsCm'])
    batches = defaultdict(set)
    for p in parts.values():
        if p['fbx'] and np.all(np.array(p['boundsMax']) >= lo-30) and np.all(np.array(p['boundsMin']) <= hi+30):
            batches[p['fbx']].add(p['id'])
    geometry, owners, faceids = [], [], []
    backing = None
    for batch, wanted in batches.items():
        for pid, m in fbx.batch_models(L / 'SourceData/FBX' / batch, wanted).items():
            t = m['V'][m['corners'][fbx.triangles(m)]] * [100, -100, 100] + parts[pid]['origin']
            keep = np.ones(len(t), dtype=bool)
            if pid == 'part_02463':
                keep[measurement['selectedPolygons']] = False
            if pid == 'part_02465':
                backing = t[82:90]
                keep[82:90] = False
            geometry.extend(t[keep])
            owners.extend([pid] * int(keep.sum()))
            faceids.extend(np.flatnonzero(keep))
    assert backing is not None
    bary = np.array([[1/3]*3, [.6,.2,.2], [.2,.6,.2], [.2,.2,.6], [.8,.1,.1], [.1,.8,.1], [.1,.1,.8]])
    points = np.einsum('bi,tij->tbj', bary, backing).reshape(-1, 3)
    directions = np.tile(-np.array([.47843, 0, .87812]), (len(points), 1))
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    distance, indices = raycast(points + directions*.01, directions, np.asarray(geometry))
    assert np.isfinite(distance).all()
    hits = np.asarray(owners)[indices]
    assert set(hits) == {'part_01792'}
    return dict(method='Seven interior barycentric samples on each of eight aligned backing polygons; inward two-sided rays, outer hood and eight backing polygons omitted.',
        sourcePart='part_02465', sourcePath=parts['part_02465']['sourcePath'], sourcePolygons=list(range(82,90)),
        samples=len(points), hitPart='part_01792', hitPath=parts['part_01792']['sourcePath'],
        sampledDistanceQuantilesCm=np.quantile(distance+.01, [0,.25,.5,.75,1]).tolist(),
        hitSourcePolygons=sorted(set(int(np.asarray(faceids)[i]) for i in indices)),
        limit='Source geometry only, sampled clearance, not an exhaustive native interference or cockpit visibility proof.',
        decision='No inward geometric cut authorized: original hull lies only about .288cm behind the existing exterior backing. Preserve all three layers.')


def main():
    contract = L / 'Docs/ArtContracts/ART-K01-01-hood-surface-main588.json'
    assert not contract.exists(), 'Reuse an existing dispatch; do not overwrite it'
    measured = load(E / 'measurement.json')
    for source in [*measured['source'], measured['parser'], measured['manifest'], measured['native'], measured['arrays']]:
        assert ref(Path(source['path'])) == source
    assert measured['selectedPolygons'] == list(range(303, 418))
    assert measured['projection']['pixelRect'] == [529, 396, 664, 442]
    assert measured['projection']['projectedPixels'] == 4488
    old = load(L / 'Docs/ArtContracts/ART-K01-01-nose-surface-main587.json')
    for image in old['baselineImages']:
        assert ref(Path(image['path']))['sha256'] == image['sha256']
    backing = backing_probe(measured)
    write(E / 'backing-clearance.json', backing)
    part = dict(id='part_02463', triangles=1222, vertices=810, slots=['mat_0239', 'mat_0237'],
        native=measured['native'], originCm=measured['originCm'], uvLayers=measured['uvLayers'],
        allowedSourcePolygons=measured['selectedPolygons'], allowedMaximumTriangles=115,
        selectedBoundsCm=measured['boundsCm'], componentAreaM2=measured['areaM2'])
    q = dict(task='MAIN588', parentGoal='MAIN577', status='author-ready',
        problem='Normal front whole-ship view shows a large uniform light hood below the windshield. Improve broad manufactured material hierarchy on that complete hood.',
        previous='MAIN587 stopped after two attempts on different parts02460/461/462; no candidate exists and those parts are not reopened.',
        sources=[*measured['source'], measured['parser'], measured['manifest'],
            ref(L / 'Content/Exterior408/Materials/M_K01_Surface.uasset'),
            ref(L / 'Content/Wayfarer/Materials/Instances/MI_mat_0239.uasset'),
            ref(L / 'Content/Wayfarer/Materials/Instances/MI_mat_0237.uasset')],
        parts=[part], measurement=ref(E/'measurement.json'), backingClearance=ref(E/'backing-clearance.json'),
        conversion='UE cm = source-local metres * (100,-100,100) + per-part manifest origin, exactly once.',
        baselineImages=old['baselineImages'], cameras=old['cameras'], shipRelativeCamera=measured['projection']['camera'],
        sourceVisibility='4488 target pixel centers in 720p source projection; source-neighbour test only, not native ID or proof of visual benefit.',
        allowed=['UV0, corresponding tangent/binormal arrays and appended private slot mat_k01hood588 on listed polygons only.',
            'Use at most one 1024 BC/ORM set and optional DirectX normal; one private MI. If normal is justified, engineering copies M_K01_Surface to a private parent and adds a UV0 Normal parameter. Do not change the shared master.',
            'Large coherent coating zones and restrained edge response within existing K01 palette. Read the complete hood at normal whole-ship size; narrow stripes or extra noise alone do not pass.'],
        protected=['All vertices/positions/indices/winding/per-corner normals, UV1, node transforms, pivots, bounds, collision and silhouette.',
            'Other1107 source polygons, original2 slots and their order, roof/brow/sides/nameplate. No shared texture/MI edits.',
            'Original hull01792, backing02465, stopped nose02460/461/462, accepted frames/glass/interiors and prior accepted hull/shoulder/engine/stern areas.',
            'Lighting/reflection/exposure, gameplay, personal saves, Unity and all frozen packages.'],
        style=['Retain quiet coating areas; material separation must have readable scale, not noisy dirt.',
            'No imaginary access doors, seam shadows or painted bevel highlights, added branding, emission or unrelated brighter light.',
            'Normal map only if a real surface finish benefit is shown; it does not authorize fake deep panel cuts. No new geometry.'],
        budget=dict(newTriangles=0, textureMaxSize=1024, texturesMax=3, privateMI=1, privateParentMax=1, attemptsMax=2),
        output=dict(root=str(A), source='source-hood-surface-p6', candidate='candidate-hood-surface-p6'),
        minimumDelivery=['Only changed single-part FBX, needed textures, editable source, per-face/per-corner change whitelist, binding and rollback.',
            'One normal-size720 same-camera same-light CPU before/after pair; native-shader approximation and any glass/source limitations explicit.',
            'If no useful result after up to two meaningful tries, deliver stop report without packaging. No long clip or enlarged close-up as success.'],
        acceptance=['Incremental UV/slot/native import and reopen checks; source1222 triangles,810 vertices, other faces untouched.',
            'Ordinary720 before/after gain is required before1080 and desktop installation. Reject mip seams, distracting patterns and cabin regression.',
            'Reuse unaffected geometry/collision/gameplay checks, do not rerun old flight/economy suites.'],
        backup=dict(task='Read-only exact classification of suspected source overlap',
            scope='part_02460/02461 versus part_02464 only; use MAIN587 stop-report first-hit observation and source FBX.',
            deliverable='One short face-ID/distance/intersection/normal-view visibility table. Distinguish coplanarity, intersection, ordered layers and changed ray ownership; absence of proof is not runtime flicker.',
            stop='No new renders, mesh edits, deletion, import or retry of accepted frame/glass. At most one analysis; if no evidenced defect, say unproven.'),
        reference=old['reference'], installed=False, unrealVerified=False, gpuVerified=False)
    write(contract, q)
    prompt = '''MAIN588：红隼完整机头盖材质样段。
先读ArtRequests MAIN588、ART-K01-01-hood-surface-main588.json与美术资源与优化清单。MAIN587两试无收益已停止，不重做02460/461/462。
主项只做batch_013/part_02463源多边形303–417（115面、4.54m²）的完整机头盖；几何、法线、UV1、原两槽、型号字与其余1107面保持。只改该域UV0/TBN、末尾私有mat_k01hood588。原生路径和SHA、MAIN584两档普通基线、相机见契约。
用完整宽幅涂层分区和有区别的粗糙度/收边改善整盖制造感，保留色系；窄灰线、碎磨损、螺丝、假高光/假检修口不能充当收益。最多1024 BC/ORM，确需才加DirectX法线，一私有MI；工程可配私有父材质Normal，不动共享件。三层外壳间距很近，不许改几何。
先一组720整船同位CPU前后，说明真实shader差异；不调灯曝光、不放大判收益。最多两试，无收益停止不硬出包。新source-hood-surface-p6/candidate-hood-surface-p6，交FBX/必要贴图/可编辑源/变化白名单/绑定回退。三个标记false，不改Unreal/Unity/存档/冻结包。
独立备用：只读核实02460/461与02464的疑似重合，具体面ID、距离/相交/共面与正常视角是否可见，区分原365像素first-hit变化与实际缺陷；无证据写未证实。最多一短表，不重渲、不删面、不改模型。
工程普通720确认收益才补1080与桌面。MAIN587无返修、重渲或重包。
'''
    (E / 'claude-prompt.txt').write_bytes(prompt.encode())
    block = '''## MAIN588 · 红隼完整机头盖材料层次（Codex，2026-11-16）

MAIN587两试无收益已收口。本轮已先在聊天给完整提示词：主项换到未处理的完整part_02463机头盖，源303–417共115面、4.54m²；不用XYZ截断完整板件。普通MAIN584前斜基线与CPU源投影对应（约4488像素；不是原生ID）。其余1107面、型号字、原两槽与全部几何/法线/UV1保护；仅UV0/TBN、末尾私有槽和≤1024 BC/ORM，必要才加法线。最多一私有MI，Normal只允许私有父材质接入。

Hood588/measurement.json保留完整盖板边界；已更正UE左右基的旧投影归档failed-right-vector。背层02465的八个同向面下面还有原始船壳01792，56个源射线采样间距约0.288cm，见backing-clearance.json；不得把采样当连续净空，也不授权几何内凹。完整盖板做宽幅材料层次，不靠窄边/脏点或假机械。

契约ART-K01-01-hood-surface-main588.json；作者source-hood-surface-p6/candidate-hood-surface-p6。独立备用只读02460/461对02464的疑似重合，交具体面/精确关系/可见性短表，不把365像素first-hit变化当GPU闪烁，不改件。主最多两试、一组720CPU对照，无正常收益停止不出包；源材质数据不冒充原生实拍。

工程只验新增UV/材质/可见性风险，普通720有收益才1080/桌面；不重跑无关玩法或已验范围。派工不等于作者已启动；当前只有CPU源测量与契约，未导入/封包/GPU/安装，桌面MAIN584保持。个人档未访问、Unity/冻结包保持，MAIN577完整目标继续。

'''
    for path in (L/'Docs/ArtRequests.md', L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(path, '## MAIN587 · 红隼船首未处理面域的材料样段', block,
            identity='## MAIN588 · 红隼完整机头盖材料层次')
    path = L/'Docs/美术资源与优化清单.md'
    raw = path.read_bytes()
    before = '下一步先量完整构件再定范围；整体目标未完成'
    after = 'MAIN588已量完整02463机头盖115面并派宽幅材料样段，三层壳间隙不足故几何保持；备用只读疑似重合。普通720收益后才1080/安装；整体目标未完成'
    assert raw.count(before.encode()) == 1
    md.atomic_write(path, raw.replace(before.encode(), after.encode(), 1), expected=raw)
    write(E/'progress.json', dict(task='MAIN588', parentGoal='MAIN577', status='author-contract-issued',
        contract=ref(contract), authorStarted=False, desktopVersion=584, runtimeChanged=False,
        noProgressTurns=0, currentGoalTurn='progress: backing constraint resolved into bounded complete-hood material task; source identity and ordinary baselines verified',
        next='Validate new private-slot UV/TBN and optional normal candidate only when delivered; no additional old-scope tests.'))
    print(json.dumps(dict(contract=ref(contract), backing=backing['sampledDistanceQuantilesCm'], gameChanged=False), ensure_ascii=False))


if __name__ == '__main__':
    main()
