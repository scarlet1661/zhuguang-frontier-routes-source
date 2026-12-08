"""Close MAIN584 from completed evidence; pin the announced MAIN585 reuse scope."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
E = L / 'Automation/Evidence/RockMain583'
N = L / 'Automation/Evidence/RockEnvironment585'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md
from Foundation574.check_views import ue_basis, xyz


def read(p):
    b = Path(p).read_bytes()
    return json.loads(b.decode('utf-16' if b.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ref(p):
    return dict(path=str(p), sha256=sha(p))


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
    if p.exists():
        assert p.read_bytes() == data, 'Existing record differs: ' + str(p)
    else:
        p.write_bytes(data)


def main():
    desktop = read(E / 'desktop-installation.json')
    assert desktop['version'] == 584 and desktop['programUpdated']
    assert sha(desktop['executable']) == desktop['executableSha256']
    assert read(E / 'normal/acceptance-verified.json')['passed']
    assert read(E / 'visual-observations.json')['passed']
    assert read(E / 'production-install.json')['installed']
    review = dict(task='MAIN584', authorTask='MAIN583', parentGoal='MAIN577',
        status='accepted-installed-desktop', authorReworkRequired=False,
        package=ref(A / 'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rockmain-p1/SHA256SUMS.txt'),
        counts=dict(contentFiles=25, totalFilesIncludingHashes=26),
        evidence={n: ref(E / p) for n, p in {
            'native': 'native-verification.json', 'visual': 'visual-observations.json',
            'originals': 'originals-for-claude.json', 'acceptance': 'normal/acceptance-verified.json',
            'production': 'production-install.json', 'desktop': 'desktop-installation.json'}.items()},
        scope='Only belt_mine/007/finish568: UV0/TBN and one private macro/MI. Original query and all shared users unchanged.',
        result='The small exposed patch behind RockC loses regular blue-grey/beige bands in both ordinary resolutions. This is a local benefit, not a whole-scene quality claim.',
        checksReused='Unchanged star map, economy, repair, navigation and accepted mother-rock/RockC checks.',
        documentationCorrection='instance-recipe tone says base below 0.5 but the actual base is 0.564. Correct wording in a future normal document update only; no parameter change, new render or repack.',
        backup='Site belt_mine/006 RockB: approach occluded, berth a small crescent. No demonstrated benefit in these views; do not make a new material.',
        limitations=['Independent synthetic natural-route trip; fixed same-pose approach pairs, not all-angle/per-hardware coverage.',
                    'Old environment-instance materials and the broader MAIN577 quality goal remain open.'],
        integration=dict(installed=True, unrealVerified=True, gpuVerified=True, version=584,
            executableSHA256=desktop['executableSha256'], rollback='MAIN582 program whitelist; remove only Number==7 private visual selection.'),
        authorFrozenFlagsUnchanged=True, personalSaveAccessed=False, broadGoalComplete=False,
        next='MAIN585: exact reuse on 22 environment instances; no repeat of accepted single-rock work.')
    review_path = L / 'Docs/ArtContracts/ART-WORLD-13-rockmain-main584-review.json'
    write(review_path, review)
    p = E / 'preparation.json'
    before = p.read_bytes()
    prep = read(p)
    prep.update(status='accepted-installed-desktop584', compiled=True, nativeRun=True, clientRun=True,
        gpuVerified=True, installed=True, limits=review['limitations'], noProgressTurns=0, liveHandle=None,
        currentGoalTurn='progress: native/ordinary visual acceptance and desktop MAIN584 installed; completion documented',
        finalReview=ref(review_path))
    assert p.read_bytes() == before
    p.write_bytes((json.dumps(prep, ensure_ascii=False, indent=2) + '\n').encode())

    table_path = L / 'Content/World428/Data/environment571.json'
    table = read(table_path)
    assert len(table['instances']) == 61
    src = A / 'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
    models = {}
    for kind, stage, number in [('RockC', 'candidate-rockc-p1', 579), ('RockMain', 'candidate-rockmain-p1', 583)]:
        package = src / stage
        folder = kind + str(number)
        recipe = read(package / 'data/instance-recipe.json')
        native = L / f'Content/World428/{folder}'
        models[kind] = dict(
            nativeMesh='/Game/World428/' + folder + '/Meshes/SM_W04_Mine_' + kind,
            nativeMaterial='/Game/World428/' + folder + '/Materials/MI_W13_' + folder + '_Photo',
            sourceFBX=ref(package / f'fbx/SM_W04_Mine_{kind}.fbx'),
            package=ref(package / 'SHA256SUMS.txt'), recipe=ref(package / 'data/instance-recipe.json'),
            nativeFiles=[ref(p) for p in sorted(native.rglob('*.uasset'))],
            uvMetresPerUnit=recipe['uvMetresPerUnit'], unchangedScalars=recipe['scalarsKeptAtParentDefault'],
            graphConstants=recipe['fixedGraphConstants'], photos=recipe['reusedPhotos'],
            macro=ref(package / f'textures/T_W13_{folder}_Macro_M.png'))
        assert len(models[kind]['nativeFiles']) == 3
    rows = []
    for row in table['instances']:
        kind = row['mesh']
        if kind not in models:
            continue
        model = models[kind]
        rows.append(dict(id=row['id'], componentTag=f"belt_mine/environment/{row['layer']}/{row['id']}",
            mesh=kind, layer=row['layer'], scale=row['scale'], current=row,
            visualAsset=model['nativeMesh'], material=model['nativeMaterial'],
            DetailTiling=model['uvMetresPerUnit'] * row['scale'] / 3.,
            SecondTiling=model['uvMetresPerUnit'] * row['scale'] / 7.5,
            rollback=dict(visualAsset=row['asset'], material=row['material'])))
    assert len(rows) == 22 and sum(r['mesh'] == 'RockC' for r in rows) == 14
    manifest_path = N / 'reuse-inputs.json'
    write(manifest_path, dict(task='MAIN585', layout=ref(table_path), models=models, instances=rows,
        unaffectedIds=[r['id'] for r in table['instances'] if r['mesh'] not in models],
        bindingRule='UV and macro are an inseparable pair. Reuse the accepted private mesh, not its Finish568 baseline.',
        detailPeriodsMetres=[3., 7.5], macroRule='Macro maps stay at UV0 x 1; existing fractures follow instance scale.',
        budget=dict(newMeshes=0, newTextures=0, addedTriangles=0, additionalTextureMipMiB=0,
                    maxTransientMaterialInstances=22, texturesPerMaterial=4, samplesPerMaterial=7)))
    views = []
    for image in read(E / 'originals-for-claude.json')['images']:
        if image['state'] != 'near-exterior-after':
            continue
        receipt = E / f"terminal/shipping/{image['height']}/phase-108.json"
        sample = read(receipt)['presentationMetrics']['samples'][-1]
        basis = ue_basis(xyz(sample['rotation'])) @ ue_basis(xyz(sample['siteRoot'].split('|')[1])).T
        views.append(dict(height=image['height'], state=image['state'], image=image,
            sourceReceipt=ref(receipt), siteEyeCm=xyz(sample['siteCameraCm']).tolist(),
            siteForward=basis[0].tolist(), siteRight=basis[1].tolist(), siteUp=basis[2].tolist(),
            horizontalFov=sample['fov'], exposure=sample['exposure']))
    write(N / 'views.json', dict(task='MAIN585', views=views,
        sourceConversion='Same environment571 axes matrix and native +90deg import correction, applied once; do not reuse the single-site offset.',
        lighting='Actual MAIN584 exposure and original lights unchanged. CPU comparison is not GPU acceptance.',
        authorCaptureBudget='One 720p before/after pair only; no new berth renders or long movies.'))
    contract_path = L / 'Docs/ArtContracts/ART-WORLD-14-environment-material-reuse-main585.json'
    contract = dict(task='MAIN585', parentGoal='MAIN577', status='author-ready',
        main='Reuse accepted RockC/RockMain private materials on exactly 22 matching environment instances.',
        inputs=ref(manifest_path), views=ref(N / 'views.json'), baselineReview=ref(review_path),
        authorRoot=str(A / 'artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1'),
        sourceDirectory='source-environment-reuse-p0', outputDirectory='candidate-environment-reuse-p0',
        owner='Claude: mapping and CPU comparison only. Codex: loader, native/ordinary acceptance and publishing.',
        expectedOutput=['README.md', 'data/reuse-bindings.json', 'reports/check.json',
            'one ordinary approach CPU before/after pair', 'backup/remaining-environment-visibility.json',
            'SHA256SUMS.txt and one handoff'],
        mappingSchema='data/reuse-bindings.json: {task:MAIN585, instances:[{id,mesh,visualAsset,material,DetailTiling,SecondTiling,rollback:{visualAsset,material}}]}; exactly the 22 input IDs, no omissions or extras.',
        allowed='Binding to two accepted meshes/materials plus per-instance DetailTiling/SecondTiling; no other scalar changes.',
        protected=['all transforms/scales', 'original query assets and collisions', 'shapes/normals/UVs',
            'accepted site 005/007 and mother rock', '39 RockB/Boulder instances', 'lights/exposure',
            'visibility/LOD/distance rules', 'shared materials', 'gameplay/save data', 'frozen packages'],
        stop=dict(maxAttempts=2, noVisibleBenefit='Stop and report; do not tune sun/exposure, increase texture resolution or extend scope.'),
        acceptance=['Exact paths/SHA/mapping/physical scale; no new asset import or old geometry retest.',
            'Native loader must separate type identity from visual path and keep Placed query mesh; original whitelist stays narrow.',
            'Only 22 private dynamic instances change two scalar parameters; no per-frame creation or shared parameter writes.',
            'Ordinary720 approach before/after first; if no clear improvement stop. If improved,1080 same pair; four captures maximum.',
            'Check no distant noise, new seams, brightness jump or loss of queried obstacles; old UI/economy/repair evidence reused.'],
        backup=dict(scope='Only environment571 RockB/Boulder in the same views; site006 excluded.',
            output='Instance IDs, actual visible regions/occluders and next-stage value or explicit no-work conclusion.',
            limit='Read-only; no asset changes, extra render series or boxes represented as visible area.'),
        installed=False, unrealVerified=False, gpuVerified=False)
    write(contract_path, contract)
    prompt = '''MAIN585：砾环中远景岩体材质复用。先读 ArtRequests、《美术资源与优化清单》及 ART-WORLD-14-environment-material-reuse-main585.json。
主项只处理 environment571 的14个RockC和8个RockMain，按RockEnvironment585/reuse-inputs.json复用已安装RockC579/RockMain583网格、私有宏观图及MAIN578照片材质。零新网格/贴图；每实例给ID、源路径/SHA、替换路径、两个细节平铺参数与回退。3m/7.5m细节周期，宏观图随原缩放；不改轮廓、法线、摆放、query、光照、距离和39个其它实例。
按views.json普通进近机位做一组720CPU前后对照，观察条带、重复和噪点；最多两次，正常视距无收益停止。映射schema见契约，资源只引用，不复制。
备用只读检查同机位剩余环境RockB/Boulder的实际可见部位/遮挡/后续价值，不能把包围盒当可见面积，不重查已收口的belt_mine/006。不制作新资源、不渲长片。
只写WORLD14/source-environment-reuse-p0与candidate-environment-reuse-p0。旧包不动；原生接入、普通实拍与桌面发布由工程完成。MAIN583已通过，无返修重包。
'''
    pp = N / 'claude-prompt.txt'
    if not pp.exists():
        pp.write_bytes(prompt.encode())
    completion = '''MAIN584 完成 N584-01：MAIN583 RockMain候选989e1c27已原生导入/重开、普通720/1080四张同位对照通过，三个私有资产及桌面MAIN584（25afa024）已安装核对。只改善RockC后方一小块规则色带，无新增轮廓/明暗突变；1280面/原query/其它资产不变。回执ArtContracts/ART-WORLD-13-rockmain-main584-review.json；原图RockMain583/originals-for-claude.json。作者无需返修/重渲/重包；.564的below .5说明勘误只留下一次文档更正。RockB站点006当前无制作价值。快捷方式/原UserDir不变，个人档未访问、Unity/冻结包保持，MAIN582回退保留；整体MAIN577仍未完成。\n\n'''
    block = '''## MAIN585 · 环境岩体复用已验材质（Codex，2026-11-16）

MAIN584已安装，正常进近上缘环境岩仍保留旧条带。已在聊天先给完整Claude主备提示词。主项只做14个RockC+8个RockMain环境实例的复用表及一组720CPU对照；新网格/贴图/增面均为0。逐ID、现装源/SHA、私有替换与3m/7.5m细节周期见RockEnvironment585/reuse-inputs.json；真实相机/原图见views.json。不是重做已验站点单件，不让39个RockB/Boulder自动换材质。

契约ArtContracts/ART-WORLD-14-environment-material-reuse-main585.json；作者单写WORLD14/source-environment-reuse-p0和candidate-environment-reuse-p0。备用只读同机位剩余环境RockB/Boulder实际可见区与制作价值，不用包围盒冒充可见面积、不渲长片。两次无收益停止；MAIN583无返修重包。

工程先备绑定/尺度检查与局部选择器：保持原类型白名单及Placed query，私有可见网格绑定两项尺度参数，原摆放/碰撞/LOD/灯光不变。冻结交付后仅验新增实例风险，普通720有收益才1080，共四图；未验不发布。当前桌面MAIN584；个人档/Unity/冻结包保持。新派工不意味着作者进程已启动。
'''
    for path in (L / 'Docs/ArtRequests.md', A / 'docs/并行开发.md'):
        md.insert_before(path, '## MAIN583 · 单块 RockMain', completion, identity='MAIN584 完成 N584-01')
        md.insert_before(path, '## MAIN584 · RockMain 单件', block, identity='## MAIN585 · 环境岩体复用已验材质')
    path = L / 'Docs/美术资源与优化清单.md'
    old = path.read_bytes()
    lines = old.decode('utf-8').splitlines(keepends=True)
    matches = [x for x in lines if x.startswith('| 1 | 母岩迎进近面')]
    assert len(matches) == 1
    updated = '| 1 | 母岩迎进近面及自然/切削纹理尺度；备用北侧破碎机—输送机接合 | MAIN578母岩、MAIN582 RockC、MAIN584 RockMain已原生/普通两档验收并安装；设备接合复用旧验收。MAIN584仅改善后方小块规则条带，零增面/原query不变。MAIN585只复用已验两类材质到22环境实例，零新资源，作者映射/CPU待交；39个其它实例和已验单件不动。整体目标仍在推进 |\r\n'
    if matches[0] != updated:
        md.atomic_write(path, old.replace(matches[0].encode(), updated.encode(), 1), expected=old)
    print('MAIN584 closed; MAIN585 author contract and 22 pinned inputs ready.')


if __name__ == '__main__':
    main()
