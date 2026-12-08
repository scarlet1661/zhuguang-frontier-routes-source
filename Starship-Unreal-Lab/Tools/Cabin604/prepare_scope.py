"""Publish a bounded geometry-first author scope from the read-only source survey."""
from pathlib import Path
import hashlib
import importlib.util
import json
import re
import sys
import numpy as np

L = Path(__file__).resolve().parents[2]
G = L.parent
E = L / 'Automation/Evidence/Cabin604'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ref(p):
    return dict(path=str(p), sha256=sha(p))


def read(p):
    return json.loads(Path(p).read_bytes())


def write(p, v):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(v, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def main():
    contract_path = L / 'Docs/ArtContracts/ART-K01-04-cockpit-structure-main604.json'
    assert not contract_path.exists(), 'Read existing task instead of overwriting it.'
    survey = read(E / 'source-survey.json')
    manifest = read(L / 'SourceData/import-manifest.json')
    parts = {p['id']: p for p in manifest['parts']}
    actors = {a['actor']: a for a in read(L / 'SourceData/runtime-bindings.json')['actors']}
    primary = ['part_00122', 'part_00127', 'part_02241', 'part_02243']
    backup = ['part_00095']
    selected = primary + backup
    parser = G / 'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1/source/fbx_raw.py'
    spec = importlib.util.spec_from_file_location('scope604_raw', parser)
    raw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(raw)
    original_parse = raw.parse_fbx
    parsed = {}
    def cached(p):
        if str(p) not in parsed:
            parsed[str(p)] = original_parse(p)
        return parsed[str(p)]
    raw.parse_fbx = cached
    scopes = []
    for pid in selected:
        p = parts[pid]
        fbx = L / 'SourceData/FBX' / p['fbx']
        native = L / 'Content/Wayfarer/Meshes' / (Path(p['fbx']).stem + '_' + pid + '.uasset')
        assert p['origin'] == [0,0,0] and not actors[pid]['collisionEnabled'] and not actors[pid]['mechanism']
        m = raw.model_mesh(fbx, pid)
        v = np.array(m['vertices']) * [100,-100,100]
        t = v[np.array(m['polygons'], int)]
        assert len(t) == p['triangles']
        scopes.append(dict(p, group='main' if pid in primary else 'backup', source=ref(fbx),
                           native=ref(native), nativeAsset='/Game/Wayfarer/Meshes/' + native.stem,
                           runtimeBinding=actors[pid], materials=['/Game/Wayfarer/Materials/Instances/MI_'+s for s in p['slots']],
                           verticesUeCm=v.tolist(), sourceTriangles=m['polygons']))
    # Identifies author input only. No native current-scene ray/collision claim.
    changed = set(selected)
    neighbors = []
    for p in parts.values():
        if p['id'] in changed or p['kind'] != 'visual' or not p.get('fbx'):
            continue
        if all(p['boundsMax'][i] >= [640,-310,50][i] and p['boundsMin'][i] <= [925,-150,255][i] for i in range(3)):
            neighbors.append({k:p[k] for k in ['id','name','origin','boundsMin','boundsMax','fbx','slots']})
    originals = L / 'Automation/Evidence/Console603/originals-for-claude.json'
    images = [x for x in read(originals)['images'] if x['state'] in ['left-after','centre-after']]
    assert len(images) == 4
    for x in images:
        assert sha(x['path']) == x['sha256']
    runtime = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    selectors = [runtime/'WayfarerCockpit600.h', runtime/'WayfarerControls602.h', runtime/'WayfarerConsole603.h']
    all_runtime_text = '\n'.join(p.read_text('utf-8-sig') for p in runtime.iterdir() if p.suffix in ['.cpp','.h','.inl'])
    assert all(pid not in all_runtime_text for pid in selected), 'An existing runtime special case needs review before assigning.'
    # The raw source layers distinguish smooth shading from a triangular silhouette.
    normal_rows = []
    for pid, faces in [('part_00122',[32,34]),('part_02243',[0,2])]:
        m = raw.model_mesh(L/'SourceData/FBX'/parts[pid]['fbx'],pid)
        v=np.array(m['vertices'])*[100,-100,100];t=v[np.array(m['polygons'],int)]
        n=np.array(next(iter(m['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
        for face in faces:
            geom=np.cross(t[face,1]-t[face,0],t[face,2]-t[face,0]);geom/=np.linalg.norm(geom)
            ns=n[face]/np.linalg.norm(n[face],axis=1)[:,None]
            angle=np.degrees(np.arccos(np.clip(abs(ns@geom),0,1)))
            normal_rows.append(dict(id=pid,face=face,maxCornerPlaneDeviationDegrees=float(max(angle))))
    write(E/'normal-scope.json',dict(sourceNormals=normal_rows,
          conclusion='Several distinct-brightness samples lie on the same original triangle. Do not sculpt the existing triangular lighting boundary into panels. Exact light/shadow cause has not been revalidated.',
          gpuVerified=False,gameModified=False))
    contract = dict(task='MAIN604',parentGoal='MAIN577',kind='Geometry-first cabin author candidate',
        userCorrection='MAIN603 material/edge improvement is insufficient evidence of the requested visible structural detailing. Do not repeat millimetric grooves as the main deliverable.',
        author='Claude',integration='Codex',gameplayEnabled=False,installed=False,unrealVerified=False,gpuVerified=False,
        branch='codex/exterior-seams-v78',baselineCommit='065ff880',desktop=603,
        roots=dict(game=str(G),author=str(G/'Starship-Interior/artifacts/gameplay-art/ART-K01-04-cockpit-structure-v1')),
        inputs=[ref(L/'SourceData/import-manifest.json'),ref(L/'SourceData/runtime-bindings.json'),ref(parser),ref(originals),ref(E/'source-survey.json')],
        sourceParts=scopes,
        main=dict(ids=primary,
            objective='A complete left sidewall-to-window-sill lining module reads as assembled panels, a framed service cover, broad edge returns and a joined upright under uniform grey material at a normal seated view.',
            editableDomains={
                'part_00122':'Only the forward portion X >= 650 cm. Retain the aft region and old outer/back surfaces; preserve original boundary vertices. Split straddling triangles at the domain plane without moving the protected surface.',
                'part_00127':'Existing left junction rib. Retain its outer/window boundary and attachment ends; reshape the cabin-facing profile and joint within the stated envelope.',
                'part_02241':'Cabin-facing lower return below Z=187 cm. Upper window frame and aperture boundary remain unchanged. Keep original continuous backing; add raised frame/inset lid as a closed layer.',
                'part_02243':'Only original zero-based triangles 0,1,2,3 (left lower lining). Original continuous backing stays; frame and inset are built toward cabin. Faces 4..17, front and right side remain geometrically identical.'},
            envelope=dict(maxCabinwardOffsetCm=3, direction='toward cabin, using the local original plane normal oriented toward eye (725,0,187); never outward through the original hull',
                protected='Original outer silhouette, glass/sky visibility, closing seams and backing; no new intersection with protected neighbors or player/seat path.',
                boundary='At fixed attachments and window perimeter, taper to original contact. Do not enlarge the window frame into previously open glass.'),
            design=dict(panelScaleCm=[30,70],frameWidthCm=[3,6],layerDepthCm=[1.5,3],
                intendedFeatures=['Few broad removable lining panels with edge thickness','One framed service cover with a recessed grip','One coherent upright/joint and lower cable-cover return'],
                exclude=['Noise-scale grooves','Decorative screw fields','New emissive lines','New text or fake interactive controls','Baked current shadow triangles']),
            budget=dict(lod0MaxTotalTriangles=6000,lod1MaxTotalTriangles=3000,lod2MaxTotalTriangles=1200,newTextures=0,newMaterialInstances=0,newMaterialSlots=0),
            delivery='candidate-liner-p0; four replacement FBX per LOD using original node/slot names, origins and units; source-p0 editable files; unchanged domains/adjacency report'),
        backup=dict(ids=backup,objective='Make the return table read as an upper bearing plate, lower support/web and closure, instead of one featureless sloping lump.',
            scope='Retain original volume/silhouette, upper support/contact planes, position and neighboring pads. Rebuild cabin-facing lower/front surfaces inside the original solid; no new through hole to exterior.',
            design='Broad support web and inset access/closure face; use the same geometry-first criterion, not smaller edge scratches.',
            budget=dict(lod0MaxTriangles=900,lod1MaxTriangles=450,lod2MaxTriangles=200,newTextures=0,newMaterialInstances=0,newMaterialSlots=0),
            delivery='candidate-return-p0 independent from main; no requirement to install both'),
        protected=dict(runtimeSelections=[ref(p) for p in selectors],
            currentPrivateNeighbors='Use installed MAIN600 displays, MAIN602 controls and MAIN603 console for any new adjacency checks, not their old raw-FBX substitutes. Source and private paths are in the three selector headers and their CPU receipts.',
            receipts=[ref(L/'Automation/Evidence/Cockpit600/cpu.json'),ref(L/'Automation/Evidence/Controls602/cpu.json'),ref(L/'Automation/Evidence/Console603/cpu.json')],
            sourceBroadphaseNeighbors=neighbors,neighborListIsNotClearanceProof=True,
            rules=['No changes to 600/602/603 assets or three insert panels','No right-side duplication in this stage','No shared materials, glass, light, exposure, camera, collision, gameplay or save changes',
                   'Keep original source-coordinate convention and material-slot order; no auto materials or new collisions']),
        views=dict(originals=images,eyeCm=[725,0,187],leftTargetCm=[810,-128,112],centreTargetCm=[846,0,94],horizontalFov=76,
            rule='Use fixed camera and identical lighting. First compare before/after in one uniform opaque grey material at native720, without zoom. Material color and AO must not be the reason it passes.',
            authorCaptureBudget='At most two grey before/after pairs for main, one pair for backup per justified attempt. Reuse old originals by path/SHA; no movies.',
            engineCaptureBudget='When delivered: ordinary720 representative left view first; if visibly useful,1080 same view plus centre view to protect the controls/screens. Do not rerun accepted whole-voyage or prior geometry.'),
        acceptance=['At normal720, distinguish plate/frame/cover/support through shape and depth without relying on a color change.',
                    'Keep large calm surfaces; inspect actual functional connections, not triangle count.',
                    'No new glass/screen/controls occlusion, opening, coplanar flicker or intersection; report intended assembly contacts.',
                    'Native import/reopen and only changed geometry/UV/basis/clearance risks; prior accepted work reused.',
                    'Ordinary Shipping720/1080 visible benefit before production/desktop installation. CPU grey preview is not native visual acceptance.'],
        maxAttemptsPerItem=2,stop='If no visible geometry improvement after two evidence-based attempts, stop with failure evidence. Do not continue material work, repeat old tests or repackage frozen sources.',
        minimalHandoff=['Editable source and final LOD FBX','Original-to-candidate source/SHA/slot/transform/rollback map','Changed surface domain and protected contacts','Grey same-view comparison and only incremental checks','Separate main and backup outcomes; three author flags remain false'])
    write(contract_path,contract)
    correction='MAIN603仅证明材质与收边有局部改善；用户认为主要只变色，本轮复核认可其几何细化收益不足，不作为MAIN577结构细化达标。原生兼容证据与已装版本保留，不改写旧原图或冻结包。'
    block=f'''## MAIN604 · 左侧驾驶舱结构样段，先灰模后材质（Codex，2026-11-17）

{correction}

已先在聊天给完整提示词。主项part_00122/00127/02241和02243左侧四面，做少量宽面衬板、检修盖与接头；允许指定面域内拓扑重排、最多3cm向舱内结构，保留连续背板/外轮廓/窗口。备用part_00095左回台的承板、支撑、收口；原包络和承托面不变。零新贴图/实例，原槽复用；不改已验MAIN600/602/603、右侧、碰撞、通道、玩法或存档。

契约ART-K01-04-cockpit-structure-main604.json（{sha(contract_path)[:8]}）；源FBX、5件现装资产与父绑定均锁定。Cabin604/source-survey.json只用MAIN603原图相机定位原件；未启动Unreal，不是原生遮挡证明。几处三角明暗位于同一源三角面，不能按阴影刻板缝；工程尚未确认具体光源根因，不重复MAIN205旧参数试验。

每项最多两次。正常720统一灰材质看清结构后才交候选；主6000/3000/1200三角上限，备900/450/200，上限不作为收益指标。正常两档实拍有明显改善才安装。作者候选尚未交付，本轮只完成定位和派工边界，桌面仍MAIN603，未运行GPU或新游戏检查。个人档/Unity/冻结包保持，未清理不明文件。

作者新目录ART-K01-04-cockpit-structure-v1，先source-p0，主candidate-liner-p0、独立备candidate-return-p0；不为待验重出MAIN601。下一工程动作先做现有明暗的有界诊断或接收新灰模；已通过未受影响检查不重跑。

'''
    for path in [L/'Docs/ArtRequests.md',G/'Starship-Interior/docs/并行开发.md']:
        md.insert_before(path,'## MAIN603 ·',block,identity='## MAIN604 ·')
    checklist=L/'Docs/美术资源与优化清单.md';b=checklist.read_bytes()
    anchor='## 已完成阶段 · MAIN571'
    assert b.count(anchor.encode())==1
    addition=f'''### MAIN604 · 几何细化验收纠偏（2026-11-17）

{correction}

新主项左侧舱壁—窗下内衬完整结构样段；独立备左回台连接。正式契约ART-K01-04-cockpit-structure-main604.json。先在同机位、同光照、统一灰材质下检验板件厚度与连接关系，正常720不放大仍明确才做后续接入。颜色更深、增面或细密刻线不能单独通过。该标准补足当前结构细化阶段，不撤销其它已验材料工作，也不重跑未改资产。

'''
    md.atomic_write(checklist,b.replace(anchor.encode(),md.crlf(addition)+anchor.encode(),1),expected=b)
    checkpoint=L/'Automation/Evidence/Surface577/goal-blocked-audit.json'
    (E/'goal-checkpoint-before.json').write_bytes(checkpoint.read_bytes())
    g=read(checkpoint)
    g.update(previousCheckpoint=ref(E/'goal-checkpoint-before.json'),
        previousTurnClassification='Progress: user feedback and existing603 images show material improvement did not achieve the intended structural detailing.',
        currentTurnClassification='Progress: actual screen regions mapped to original geometry; author scope and grey-geometry acceptance fixed in MAIN604; no game/GPU retest.',
        consecutiveBlockedTurns=0,blocker=None,next='MAIN604 author geometry candidate; independent bounded cabin shading diagnosis can proceed. Preserve installed603, no claim that millimetric console edges complete structural quality.')
    g['requirements']['cabinStructuralDetail']='Not achieved: MAIN603 geometry benefit insufficient per user/current images. MAIN604 source-pinned complete left liner module plus independent return support assigned; no candidate yet.'
    g['evidence'].append(ref(contract_path))
    write(checkpoint,g)
    write(E/'progress.json',dict(task='MAIN604',status='scope-ready',goalComplete=False,desktop=603,
        lastCompleted='Screen-to-source CPU identification and bounded geometry-first main/backup contract recorded.',
        next='Read new author geometry when present; separately diagnose current cabin shading if useful. No old accepted tests rerun.',
        contract=ref(contract_path),gpuUsed=False,gameModified=False,authorCandidateExists=False))
    print(json.dumps(dict(contract=ref(contract_path),parts=selected,sourceNormals=normal_rows),ensure_ascii=False))


if __name__ == '__main__':
    main()
