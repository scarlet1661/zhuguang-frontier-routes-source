"""MAIN509: pin the installed C03 art baseline and publish one bounded author task.

No Blender, Unreal, GPU, player data, or frozen-package writes.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
SHIP = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P8 = SHIP / 'candidate-p8-interior-material'
OUT = LAB / 'Automation/Evidence/Detail509'
CONTRACT = LAB / 'Docs/ArtContracts/ART-SHIP-C03-coldchain-detail-main509.json'
sys.path.insert(0, str(SHIP / 'source-p8-interior-material'))
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
import p8_common as source
from shared_markdown import insert_before


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text('utf-8-sig'))


def pin(path, value):
    data = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError('Existing MAIN509 identity differs; review before replacing: ' + str(path))
    else:
        path.write_bytes(data)


def resource(path):
    return dict(path=str(path), sha256=sha(path))


def inventory(name):
    source.SRC[name] = str(P8 / 'fbx' / (name + '.fbx'))
    d = source.load(name)
    parts = []
    offset = 0
    for p in source.pieces_of(name):
        count = len(p['F'])
        first = int(d['starts'][offset])
        last = int(d['ends'][offset + count - 1]) + 1
        # Per-corner data preserves winding, seam normals, UV0 and slot identity.
        corners = d['V'][d['corner'][first:last]]
        fp = hashlib.sha256()
        for a in (corners, d['NC'][first:last], d['uv0'][first:last]):
            fp.update(a.astype('<f8').tobytes())
        fp.update(json.dumps(d['slot'][offset:offset + count]).encode())
        vertices = source.np.asarray(p['V'])  # Piece records are already UE centimetres.
        parts.append(dict(name=p['name'], originalFaceStart=offset, originalFaceCount=count,
            triangles=sum(len(f) - 2 for f in p['F']),
            minUECm=vertices.min(0).tolist(), maxUECm=vertices.max(0).tolist(),
            originalCornerDigest=fp.hexdigest(),
            editable=name.startswith('SM_C03_Cooling_') or p['name'].startswith('cold_')))
        offset += count
    assert offset == len(d['ends'])
    return dict(source=resource(P8 / 'fbx' / (name + '.fbx')),
        triangles=int(sum(d['ends'] - d['starts'] - 1)), slots=d['slotOrder'], parts=parts)


def main():
    assert sha(P8 / 'SHA256SUMS.txt') == 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'
    bindings_path = LAB / 'Content/Vessels/C03/bindings.json'
    bindings = read(bindings_path)
    names = ['SM_C03_Cooling_A', 'SM_C03_Cooling_B', 'SM_C03_Interior']
    meshes = {n: inventory(n) for n in names}
    assert meshes[names[0]]['triangles'] == meshes[names[1]]['triangles'] == 24
    editable = [p for p in meshes[names[2]]['parts'] if p['editable']]
    assert len(editable) == 24
    protected = read(P8 / 'data/protected-screens.json')
    assert protected['protected']['faces'] == 33
    installed = []
    native = read(LAB / 'Automation/Evidence/Vessel472/native-r2/assets.json')['assets']
    for row in bindings['scene']['meshes']:
        if row['id'] not in names + ['SM_C03_Deck']:
            continue
        asset = LAB / 'Content' / (row['path'].split('.')[0].removeprefix('/Game/') + '.uasset')
        key = str(asset.relative_to(LAB))
        assert sha(asset) == native[key], 'Installed mesh differs from accepted source: ' + key
        installed.append(dict(id=row['id'], unrealPath=row['path'], **resource(asset)))
    originals = read(LAB / 'Automation/Evidence/Cabin483/originals-for-claude.json')
    images = [x for x in originals['images'] if x['state'] in ['cabin-aisle', 'cabin-helm']]
    for x in images:
        assert sha(x['path']) == x['sha256']
    source_files = [P8 / 'data/bindings.json', P8 / 'data/protected-screens.json',
        SHIP / 'candidate-p5-window-liner/data/p5.json', SHIP / 'staging-p0/data/layout.json',
        SHIP / 'candidate-p1-mechanisms/data/seat-and-headroom.json']
    # Freeze only existing interfaces, not an alternative runtime schema.
    invariants = {k: bindings[k] for k in ['routes', 'instruments', 'services', 'deck']}
    invariants['scene'] = {k: v for k, v in bindings['scene'].items() if k != 'meshes'}
    baseline = dict(task='MAIN509', date='2026-11-14', engineVersion='MAIN507',
        package=resource(P8 / 'SHA256SUMS.txt'), runtimeBinding=resource(bindings_path),
        meshInventory=meshes, installedMeshes=installed, references=[resource(p) for p in source_files],
        protectedInterfaces=invariants, protectedScreens=protected['protected'],
        baselineImages=images, imageStatus='Existing MAIN483 Shipping evidence, not new MAIN509 pictures.',
        awaitingAuthor=True, unrealVerified=False, gpuVerified=False, installed=False)
    pin(OUT / 'baseline.json', baseline)
    contract = dict(task='MAIN509', date='2026-11-14', name='C03 complete cold-chain working area refinement',
        goal='Readable functional structure at normal walking and service distance, with the existing ship silhouette and gameplay intact.',
        approvedScope='Local geometry rebuilding explicitly approved by user. MAIN471 UV-only restriction does not apply to the editable regions below.',
        goalPhases=[dict(id=1, name='冷链作业区', state='author-ready'),
            dict(id=2, name='驾驶舱', state='backup design now; mesh phase follows'),
            dict(id=3, name='主船壳与双喷口', state='planned'),
            dict(id=4, name='登船及装卸区', state='planned; retain 38-degree ramp')],
        overallNetAddedLOD0Limit=30000, stageNetAddedLOD0Limit=8000,
        editableSource=str(SHIP / 'source-p16-coldchain-detail'), output=str(SHIP / 'candidate-p16-coldchain-detail'),
        baseline=resource(OUT / 'baseline.json'), sourceMeshes={n: meshes[n]['source'] for n in names},
        installedSources=installed, meshNames=names,
        editableInteriorPieces=[p['name'] for p in editable],
        modelling=['Cooling_A/B: bevelled cabinet shells, recessed service faces, ventilation, bases and connectors with plausible destinations.',
            'Four cold bays: insulated edges, loading-mouth frames and fixed attachment details; no bay-door animation.',
            'Add local junction details inside existing cabinet/bay solid envelopes. Do not fill clear cargo or walking volumes.',
            'Retain calm broad surfaces; avoid uniform bolt fields, random pipes, excessive dirt and decorative emission.'],
        protection=['Keep all non-cold_ Interior pieces, including their geometry, winding, normals, UVs and slot bindings.',
            'Deck/Hull/Glass, all moving parts and lighting stay unchanged. No additional collision.',
            'Keep 33 instrument/support faces and shared MI_mat_0003 unchanged. Five live cockpit/cooling screens stay at current transforms.',
            'Keep cabinet minimum Y=277 cm and service contact planes fixed; inset detail into existing solids.',
            'Keep robot contacts, feet positions, screen rectangles, routes, cargo capacities and usable clearances from baseline.json.',
            'Do not shrink away the visible contact surface under existing robot contact points. No fictitious controls, readings or extra interaction.'],
        material=dict(reuse='Installed P8 materials; shared instances unchanged.', maxNewTextureSets=1,
            maxTextureSize=2048, maxNewPrivateInstances=4,
            optionalDetailAtlas='One shared BC / DirectX Normal / ORM trim atlas if necessary; no per-object texture sets.',
            slots='Keep existing names/order and protected bindings; at most two additional private detail slots per changed mesh, reuse them across all three meshes.'),
        coordinates='UE cm, +X forward/+Y starboard/+Z up; keep source node transforms/units and current import convention.',
        delivery=['Editable source and changed FBX only; unchanged files referenced by path/SHA.',
            'data/changed-parts.json: old piece -> new face ranges; list additions and omissions explicitly.',
            'data/bindings.json and rollback/reuse map; preserve model identity and material roles.',
            'Affected geometry, protected surfaces/contact planes, volume and shading checks; reuse old evidence for unchanged parts.',
            'LOD1/2 only for substantially increased meshes; retain working openings, use current installed geometry as distant fallback rather than pre-windshield P0.',
            'At most two 720p before/after camera pairs; no animation film. CPU previews are not GPU acceptance.'],
        views=[dict(id='aisle', eyeUECm=[70,200,140], targetUECm=[-400,290,45], horizontalFov=76,
            basis='Cabin483 ordinary installed capture, retained baseline images'),
            dict(id='service', eyeUECm=[-170,170,140], targetUECm=[-330,280,100], horizontalFov=76,
                basis='Engineering proposed walking/service view; validate line of sight, do not present as existing Shipping evidence')],
        backup=dict(name='Driving station structural design', output='Same handoff, design only; no second replacement package.',
            sources=[str(SHIP / 'candidate-p8-interior-material/fbx/SM_C03_Interior.fbx'),
                str(SHIP / 'candidate-p1-mechanisms/data/seat-and-headroom.json')],
            camera=bindings['instruments']['camera'],
            goal='One proposal for console shell, screen rear support, seat and liner junctions, with fixed screen/camera/ingress envelopes.',
            maxImages=2, noNewMeshDelivery=True),
        acceptance=['Normal 720p/1080p aisle and service views show useful cabinet/frame/base structure without zooming or altered exposure.',
            'Only changed walk/service/robot clearance and any nearby mechanism risk are checked; no unrelated voyage/transaction regression.',
            'Isolation import first; one ordinary-client visual pass before desktop installation. Never alter personal saves or Unity.'],
        maxAttempts=2, renderThreads=4, cpuTargetPercent=20,
        stop='No visible benefit after two justified attempts: report cause and stop that direction. No repeated repackaging or long renders.',
        installed=False, unrealVerified=False, gpuVerified=False)
    pin(CONTRACT, contract)
    block = '''## MAIN509 · 雪鸮可见模型精修目标启动：冷链作业区首批（Codex，2026-11-14）

用户已明确选定雪鸮整条体验，并允许局部重建几何。目标顺序：冷链作业区→驾驶舱→主船壳/双喷口→登船装卸；通过必要验收后逐批更新桌面，四批收口后不自动扩展船站或玩法。整体轮廓、门窗位置、货量、机构、存档、Unity备用与冻结包保持。总新增LOD0预算30000三角，首批8000；这覆盖旧P8只准UV的限制，仅限新白名单。

Claude主项：按ART-SHIP-C03-coldchain-detail-main509.json，以已装P8重建Cooling_A/B和Interior的24个cold_部件，并在原实体包络内完善作业区接合。三屏33面、两冷却屏、机器人接触、通道和货物空间保持。源source-p16-coldchain-detail，候选candidate-p16-coldchain-detail。备用为同包驾驶台/座椅/内衬结构方案，固定相机/屏幕/进出边界，不先交网格。先收MAIN508已有两项绑定小修后连续做本主项；不扩UI返修。完整提示词已先在聊天发出。

工程已登记活动目标；Detail509/baseline.json锁定现装源件、原生资产、逐部件可改面/保护摘要、运行接口和MAIN483原图SHA。当前桌面/编辑器仍MAIN507，本轮未修改运行资产或启用GPU，不把旧图当本轮改善。GPU单次观察7%，无常见游戏客户端；本轮无候选可拍，不因此启动窗口。待作者三件细化候选后只验新增风险，正常视距有改善才安装。未修改个人档/Unity/作者包，不复制uasset或重建引擎。

验收与工作量：每批最多两个代表机位×两档，旧证据复用；同方向最多两次有依据尝试。冷链完成后转驾驶舱，不将逐个螺丝、调色或缺图回填变成新阶段。活动目标尚未完成，当前依赖作者候选交付。

'''
    for p in [LAB/'Docs/ArtRequests.md', ROOT/'Starship-Interior/docs/并行开发.md']:
        before = p.read_bytes()
        insert_before(p, '## MAIN508 · UI17收口，UI18两项绑定小修；本轮结束后待命', block, identity='## MAIN509 · 雪鸮可见模型精修目标启动')
        if before != p.read_bytes():
            assert p.read_bytes().endswith(before), 'Older shared-log body changed'
    p = LAB/'Docs/美术资源与优化清单.md'
    insert_before(p, 'MAIN508：UI17 P2已只读收口',
        'MAIN509：用户批准雪鸮四批可见模型精修，并允许局部几何重建。先冷链作业区完整样段（两机组/四保温货位/通道接合，净增≤8000面），备用驾驶舱结构设计；下一批驾驶舱、主壳喷口、登船装卸依次推进。总净增≤30000面。按coldchain-detail-main509契约保护实际屏面/接触/货物与通行接口，复用P8与现有灯光。旧只改UV限制不约束本次白名单；旧失败调色/起落架无收益项不重开。候选未交，不封包，桌面仍MAIN507。',
        identity='MAIN509：用户批准雪鸮四批可见模型精修')
    print(json.dumps(dict(task='MAIN509', contract=str(CONTRACT), baseline=str(OUT/'baseline.json'),
        sourceMeshes=len(meshes), editableInteriorParts=len(editable), installedBaselineMatched=len(installed),
        referencedImages=len(images), candidatePresent=(SHIP/'candidate-p16-coldchain-detail').exists(),
        runtimeChanged=False, gpuUsed=False), ensure_ascii=False))


if __name__ == '__main__':
    main()
