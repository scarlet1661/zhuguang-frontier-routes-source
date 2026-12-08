"""Record accepted MAIN582 and the announced, single-instance MAIN583 scope."""
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
E = L / 'Automation/Evidence/RockC579'
N = L / 'Automation/Evidence/RockMain583'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md
from Foundation574.check_views import ue_basis, xyz
from Rock568 import mesh_delta as fbx


def read(p):
    b = Path(p).read_bytes()
    return json.loads(b.decode('utf-16' if b.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ref(p):
    return dict(path=str(p), sha256=sha(p))


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if p.exists():
        assert p.read_bytes() == data, 'Existing record differs: ' + str(p)
    else:
        p.write_bytes(data)


def main():
    desktop = read(E / 'desktop-installation.json')
    assert desktop['version'] == 582 and desktop['programUpdated'] and not desktop['personalSaveAccessed']
    assert read(E / 'normal/acceptance-verified.json')['passed']
    assert read(E / 'visual-observations.json')['passed']
    assert read(E / 'production-install.json')['installed']
    review_path = L / 'Docs/ArtContracts/ART-WORLD-13-rockc-main582-review.json'
    review = dict(task='MAIN582', authorTask='MAIN579', parentGoal='MAIN577',
        status='accepted-installed-desktop', authorReworkRequired=False,
        package=ref(A / 'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rockc-p1/SHA256SUMS.txt'),
        evidence={n: ref(E / p) for n, p in {
            'native': 'native-verification.json', 'visual': 'visual-observations.json',
            'originals': 'originals-for-claude.json', 'acceptance': 'normal/acceptance-verified.json',
            'production': 'production-install.json', 'desktop': 'desktop-installation.json'}.items()},
        scope='Only belt_mine/005/finish568: UV0/TBN and one private macro/MI; original query and all shared users unchanged.',
        result='Both ordinary 720p and 1080p paired approach views show irregular grain and fractures replacing regular wrapping bands.',
        checksReused='Unchanged star map, economy, repair, navigation and accepted mother-rock checks.',
        limitations=['Independent synthetic voyage; fixed approach pairs, not all-angle/per-hardware coverage.',
            'Remaining old RockMain stripes and broader MAIN577 material quality remain open.'],
        integration=dict(installed=True, unrealVerified=True, gpuVerified=True, version=582,
            executableSHA256=desktop['executableSha256'], rollback='MAIN581 program whitelist; select original Finish568 visual mesh for the single component.'),
        authorFrozenFlagsUnchanged=True, personalSaveAccessed=False, broadGoalComplete=False,
        next='MAIN583: one RockMain instance, no repeat RockC work.')
    write(review_path, review)

    old = read(L / 'Docs/ArtContracts/ART-WORLD-13-rockc-material-main579.json')
    contract = copy.deepcopy(old)
    contract.update(task='MAIN583', date='2026-11-16', status='author-ready',
        playerProblem='The separate old RockMain behind the accepted RockC still shows regular wrapping colour bands in the MAIN582 ordinary approach image.')
    assembly_file = L / 'Content/World428/Data/assembly.json'
    rows = {x['id']: x for x in read(assembly_file)['pieces']}
    srcbase = A / 'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
    runtime = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp'
    source = srcbase / 'candidate-rocks-p0/fbx/SM_W04_Mine_RockMain.fbx'
    geom = fbx.arrays(fbx.k.read(source))
    assert len(geom['vertices']) == 642 and len(geom['indices']) == 1280
    assert geom['names'] == ['MI_W04_GreyRock']
    import numpy as np
    site_vertices = geom['vertices'][:, [1, 0, 2]] + rows['belt_mine/007']['locationUeCm']
    error = float(np.max(np.abs(np.array([site_vertices.min(0), site_vertices.max(0)]) - rows['belt_mine/007']['boundsUeCm'])))
    assert error < .01
    main_scope = contract['main']
    main_scope.update(instance='belt_mine/007', componentTag='belt_mine/007/finish568',
        activeVisualAsset='/Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain',
        native=ref(L / 'Content/World428/Finish568/Meshes/SM_W04_Mine_RockMain.uasset'),
        source=ref(source), assembly=rows['belt_mine/007'],
        suggestedAsset='/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain',
        outputSource=str(srcbase / 'source-rockmain-p1'), outputPackage=str(srcbase / 'candidate-rockmain-p1'))
    main_scope['geometry'].update(triangles=1280, vertices=642)
    main_scope['material'].pop('bindingPreparation', None)
    main_scope['material']['physicalScale'] = 'Derive UV/tiling from this mesh in centimetres. Reference grain periods 3 m / 7.5 m; do not copy RockC DetailTiling/SecondTiling without measuring this UV domain.'
    main_scope['sources']['runtime'] = ref(runtime)
    main_scope['sources']['assembly'] = ref(assembly_file)
    main_scope['productionScope'] = 'Only belt_mine/007/finish568 gets a private path. Original query, accepted RockC/mother rock and all 61 environment instances stay unchanged; eight environment RockMain users keep Finish568.'
    contract['backup'] = dict(kind='read-only visibility assessment; no new mesh, material or renders',
        instance='belt_mine/006', source=ref(srcbase / 'candidate-rocks-p0/fbx/SM_W04_Mine_RockB.fbx'),
        native=ref(L / 'Content/World428/Finish568/Meshes/SM_W04_Mine_RockB.uasset'),
        assembly=rows['belt_mine/006'], views='Reuse the supplied ordinary approach and berth images by path/SHA.',
        output='backup/rockb-visibility.json: visible regions, actual occluders, normal-view benefit opportunity or explicit no-work conclusion. Bounding boxes alone are not visibility evidence.')
    contract['ordinaryBaseline'] = ref(E / 'originals-for-claude.json')
    contract['identification'] = ref(E / 'next-rock-identification.json')
    contract['stop'] = ['One clear normal-view improvement closes this single-rock stage.',
        'Maximum two low-cost attempts; no clear normal-view benefit means stop and retain the old material.',
        'No light/exposure, geometry, normal, collision, shared material or additional rock changes.',
        'Do not rerender or repackage accepted RockC or mother rock; do not use enlarged/changed cameras to claim benefit.']
    # Current ordinary approach cameras; prior berth camera is context only.
    images = read(E / 'originals-for-claude.json')['images']
    views = []
    for image in images:
        if image['state'] != 'near-exterior-after':
            continue
        receipt = E / f"terminal/shipping/{image['height']}/phase-108.json"
        sample = read(receipt)['presentationMetrics']['samples'][-1]
        basis = ue_basis(xyz(sample['rotation'])) @ ue_basis(xyz(sample['siteRoot'].split('|')[1])).T
        views.append(dict(height=image['height'], state=image['state'], image=image,
            sourceReceipt=ref(receipt), siteEyeCm=xyz(sample['siteCameraCm']).tolist(),
            siteForward=basis[0].tolist(), siteRight=basis[1].tolist(), siteUp=basis[2].tolist(),
            horizontalFov=sample['fov'], exposure=sample['exposure'], requiredCapture=True,
            cameraNote='Actual natural-route approach, exterior orbit manually turned as recorded; no full-scene object-ID mask.'))
    for v in read(E / 'views.json')['views']:
        if v['state'] == 'berth-wide-after':
            v = copy.deepcopy(v)
            v.pop('rockCProjectedVertexBounds', None)
            v['requiredCapture'] = False
            v['use'] = 'Unchanged RockB context only; old MAIN578 image, not a MAIN582 capture.'
            views.append(v)
    write(N / 'views.json', dict(task='MAIN583', views=views,
        sourceConversion=dict(scale=1, axes=[1, 0, 2], signs=[1, 1, 1], offsetCm=rows['belt_mine/007']['locationUeCm'], boundsErrorCm=error),
        lighting='Reuse existing MAIN582 source lights, exposure and accepted material graph. Do not reconstruct or change the sun to improve the comparison.'))
    contract['views'] = ref(N / 'views.json')
    contract['visibilityDecision'] = 'The MAIN582 ordinary approach image shows the old striped patch behind RockC. Four double-sided source-ray probes among 005/006/007 identify 007; this is not a full-scene GPU ID mask. Retain normal framing; do not use projected bounds as evidence of visible benefit.'
    contract['engineeringAcceptance'] = ['Only new UV/TBN/material checks and native reopen.',
        'Same ordinary approach pose at 720/1080, four images maximum. Early 720 failure ends captures; no automatic additional berth renders.',
        'No visible repeat grid, atlas bleed or new lighting artifacts; contour and all other instances unchanged.',
        'Short motion check only if new aliasing is actually suspected; no unrelated economic/repair regression.']
    contract_path = L / 'Docs/ArtContracts/ART-WORLD-13-rockmain-material-main583.json'
    write(contract_path, contract)
    prompt = '''继续 MAIN583。先读 ArtRequests 最新段、ART-WORLD-13-rockmain-material-main583.json 和《美术资源与优化清单》。
主项：只处理 belt_mine/007/finish568 的 SM_W04_Mine_RockMain，消除 MAIN582 实拍中 RockC 后方的规则色带。1280三角、642顶点、法线、槽名顺序、包围盒、变换和碰撞全保持，只允许 UV0 及相应切线变化。复用 MAIN578 父材质和三张照片纹理，最多一个私有实例、一张1024宏观图；按本件实际尺度定重复参数，不照搬 RockC 倍率，不整体提亮。RockC、母岩、61个环境实例、设备和曝光不动。
新目录交一个 UV-only FBX、实例配方、绑定/回退、逐记录身份检查、一组正常进近前后图。参考原图与相机见 RockMain583/views.json，当前基线是 MAIN582。最多两次低成本尝试；正常视距没有明显收益即停止，不放大或换机位证明收益。
备用：只读判断 belt_mine/006 RockB 在所给进近与靠泊原图中的可见范围、遮挡和后续制作价值，交 backup/rockb-visibility.json；不改资源、不渲长片、不出另一套材质。原生导入、实拍、发布由工程完成，RockC 无需返修重包。
'''
    prompt_path = N / 'claude-prompt.txt'
    if not prompt_path.exists():
        prompt_path.write_bytes(prompt.encode('utf-8'))
    completion = '''MAIN582 完成 N582-01：MAIN579 RockC 候选 cdcb2ea0 已原生导入/重开与普通 Shipping 720p/1080p 四张前后对照通过，三个私有资产已接入，桌面 MAIN582（1bf97ae7）已核对。规律环绕条带改为不规则颗粒和断裂，320面及轮廓、原 query、共享资产、母岩、61环境实例、光照曝光不变。原图/SHA：RockC579/originals-for-claude.json；回执：ArtContracts/ART-WORLD-13-rockc-main582-review.json；验收：RockC579/normal/acceptance-verified.json。

普通程序沿独立合成档自然航路到达，仅前后同位对照暂停模拟；不称全视角或跨硬件性能通过。新增风险充分通过后停止重复检查，星图/经济/维修复用原证据。桌面快捷方式及原 UserDir 未改，个人档未访问、Unity/冻结包不动，MAIN581程序回退保留；分发ZIP未更新。Claude无需返修/重渲/重包RockC。MAIN577总体美术目标仍在推进。
'''
    next_block = '''## MAIN583 · 单块 RockMain 去条带材质（Codex，2026-11-16）

MAIN582实拍确认RockC后方仍有规则色带，源三角面定向射线识别到belt_mine/007。已先在聊天给出完整Claude提示词：只做这一个Finish568可见层，1280面/642顶点零增面，仅UV0/TBN及一个私有MI/可选1K宏观图；复用MAIN578照片纹理/父材质，尺度按本件实测。不动已验RockC、母岩、8个其它RockMain环境实例、所有共享件、轮廓、法线、query、光照和曝光。

契约ArtContracts/ART-WORLD-13-rockmain-material-main583.json；原图、实际相机与源换算RockMain583/views.json；完整提示词RockMain583/claude-prompt.txt。作者只写WORLD13/source-rockmain-p1与candidate-rockmain-p1，一组普通进近CPU对照、最多两次无收益即停。备用只读RockB在已有进近/靠泊图的可见范围和遮挡，不渲长片、不新增资源。工程待冻结后仅验UV/材质增量及普通两档四张必要对照，通过才发布；本派工不触发新封包。目前未收到该候选，不声明作者已开工。

'''
    for path in (L / 'Docs/ArtRequests.md', A / 'docs/并行开发.md'):
        md.insert_before(path, '## MAIN581 · 可旋转三维星图', completion, identity='MAIN582 完成 N582-01')
        md.insert_before(path, '## MAIN582 · 单块 RockC', next_block, identity='## MAIN583 · 单块 RockMain')
    checklist = L / 'Docs/美术资源与优化清单.md'
    raw = checklist.read_bytes()
    text = raw.decode('utf-8')
    previous = next(x for x in text.splitlines() if x.startswith('| 1 | 母岩'))
    current = '| 1 | 母岩迎进近面及自然/切削纹理尺度；备用北侧破碎机—输送机接合 | MAIN578母岩db46843c已普通两档通过，9920面轮廓/切面/台地/query/光照不变，无需重做；设备接合和基座复用既有验收。MAIN582已接入MAIN579单块RockC候选cdcb2ea0，原生重开及普通720/1080四张对照通过，桌面MAIN582发布，零增面/单实例/1.33MiB新增贴图。下一MAIN583只处理后方RockMain规则色带，1280面/642顶点保持、仅UV0/TBN和私有材质，最多两版；备用只读RockB可见范围。整体质感目标仍在推进 |'
    if previous != current:
        md.atomic_write(checklist, md.crlf(text.replace(previous, current, 1)), expected=raw)
    prep = read(E / 'preparation.json')
    prep['previousContinuationAudit'] = prep.pop('continuationAudit', None)
    prep.update(status='accepted-installed-desktop-MAIN582', review=ref(review_path),
        newEngineRun=True, next='MAIN583 new single-instance author task; no repeat RockC tests.',
        continuationAudit=dict(currentTurn='Frozen candidate arrived; native, visual, program and desktop gates completed.',
            consecutiveNoProgressTurns=0, liveHandle=None, blocker=None))
    (E / 'preparation.json').write_bytes((json.dumps(prep, ensure_ascii=False, indent=2) + '\n').encode())
    print(json.dumps(dict(review=str(review_path), contract=str(contract_path), views=str(N / 'views.json'),
        desktopVersion=582, sourceBoundsErrorCm=error), ensure_ascii=False))


if __name__ == '__main__':
    main()
