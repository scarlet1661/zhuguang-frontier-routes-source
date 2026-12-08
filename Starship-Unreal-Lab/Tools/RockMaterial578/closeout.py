"""Close the accepted stage and prepare one bounded follow-up; no engine run."""
import copy
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
E = L / 'Automation/Evidence/RockMaterial578'
N = L / 'Automation/Evidence/RockC579'
P = A / 'artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1'
W13 = A / 'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md
from Rock568 import mesh_delta as mesh
from Foundation574 import check_views as cameras

read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ref = lambda p: dict(path=str(p), sha256=sha(p))


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def replace_once(path, old, new):
    raw = path.read_bytes()
    a, b = md.crlf(old), md.crlf(new)
    assert raw == md.crlf(raw) and raw.count(a) == 1, path
    md.atomic_write(path, raw.replace(a, b, 1), expected=raw)


def main():
    now = datetime.now(timezone.utc).isoformat()
    acceptance = read(E / 'normal/acceptance-verified.json')
    desktop = read(E / 'desktop-installation.json')
    production = read(E / 'production-install.json')
    assert acceptance['passed'] and desktop['version'] == 578 and production['installed']
    assert acceptance['exeSHA256'] == desktop['executableSha256']
    assert sha(L / 'Content/World428/Data/assembly.json') == production['assembly']['sha256']
    # The prior desktop receipt carried an old packaged-world link. Correct only
    # this documentary pointer, using the already-verified MAIN578 extraction.
    old_world_link = desktop.get('packagedWorld')
    review_path = L / 'Docs/ArtContracts/ART-WORLD-14-rock-material-main578-review.json'
    if review_path.exists():
        old_world_link = read(review_path)['corrections'][0]['prior']
    desktop['packagedWorld'] = ref(E / 'normal/packaged-world/review.json')
    write(E / 'desktop-installation.json', desktop)
    review = dict(task='MAIN578', date=now, decision='accepted-and-installed',
        authorPackage=ref(P / 'candidate-material-rebuild-p0/SHA256SUMS.txt'),
        contract=ref(L / 'Docs/ArtContracts/ART-WORLD-14-rock-material-main578.json'),
        native=ref(E / 'native-verification.json'), visual=ref(E / 'normal/visual-review.json'),
        acceptance=ref(E / 'normal/acceptance-verified.json'), originals=ref(E / 'originals-for-claude.json'),
        production=ref(E / 'production-install.json'), desktop=ref(E / 'desktop-installation.json'),
        authorAttempt=1, authorAttemptLimit=2, furtherAuthorRework=False,
        authorFlagsRemainUnmodified=True, personalSaveAccessed=False,
        observations=read(E / 'visual-observations.json'),
        boundedConclusion='Both ordinary resolutions improved. Stills do not prove temporal aliasing or all-angle coverage.',
        corrections=[dict(field='desktop.packagedWorld', prior=old_world_link,
                          current=desktop['packagedWorld'], gameChanged=False)],
        parentGoalComplete=False)
    write(review_path, review)
    preparation = read(E / 'engineering-preparation.json')
    preparation.update(candidateAccepted=True, newCapture=True, gameChanged=True,
        desktop='MAIN578', next='Mother-rock stage closed; MAIN579 one RockC private material candidate is the next author task.',
        acceptance=ref(review_path))
    preparation['continuationAudit'].update(currentTurn='progress: ordinary 720/1080 pairs accepted; production and desktop MAIN578 installed',
        consecutiveNoProgressTurns=0, observedUtc=now, liveHandle=None, goalRemainsActive=True)
    write(E / 'engineering-preparation.json', preparation)

    source = W13 / 'candidate-rocks-p0/fbx/SM_W04_Mine_RockC.fbx'
    assert sha(source) == '8f127bdb868a1936efecb9ac044b26aca62bb2eddbc20975f3b35b80f5ea7485'
    geom = mesh.arrays(mesh.k.read(source))
    binding = next(x for x in read(W13 / 'candidate-rocks-p0/binding.json')['rows'] if x['instance'] == 'belt_mine/005')
    actual = next(x for x in read(L / 'Content/World428/Data/assembly.json')['pieces'] if x['id'] == 'belt_mine/005')
    assert actual == binding['assembly']
    # Raw WORLD FBX vertices are already site coordinates in metres. Validate
    # the conversion against the frozen instance bounds rather than assume it.
    raw = geom['vertices']
    expected_bounds = np.array(actual['boundsUeCm'])
    choices = []
    for scale in (1., 100.):
        for axes in ([0, 1, 2], [1, 0, 2]):
            for signs in ([1, 1, 1], [1, -1, 1], [-1, 1, 1], [-1, -1, 1]):
                p = raw[:, axes] * np.array(signs) * scale
                for offset in (np.zeros(3), np.array(actual['locationUeCm'])):
                    q = p + offset
                    error = float(np.max(np.abs(np.stack([q.min(0), q.max(0)]) - expected_bounds)))
                    choices.append((error, scale, axes, signs, offset, q))
    error, scale, axes, signs, offset, site_vertices = min(choices, key=lambda x: x[0])
    assert error < .05, error
    index = read(E / 'originals-for-claude.json')
    image_map = {(r['height'], r['state']): r for r in index['images']}
    views = []
    for height in (720, 1080):
        receipt = E / f'terminal/shipping/{height}/phase-108.json'
        for sample in read(receipt)['presentationMetrics']['samples']:
            if not sample['after']:
                continue
            root = sample['siteRoot'].split('|')
            root_basis = cameras.ue_basis(cameras.xyz(root[1]))
            eye = (cameras.xyz(sample['camera']) - cameras.xyz(root[0])) @ root_basis.T
            basis = cameras.ue_basis(cameras.xyz(sample['rotation'])) @ root_basis.T
            assert np.max(np.abs(eye - cameras.xyz(sample['siteCameraCm']))) < .005
            relative = site_vertices - eye
            depth = relative @ basis[0]
            assert depth.min() > 0
            focal = height * 16 / 9 / (2 * math.tan(math.radians(sample['fov']) / 2))
            xy = np.stack([height * 8 / 9 + focal * (relative @ basis[1]) / depth,
                           height / 2 - focal * (relative @ basis[2]) / depth], axis=1)
            views.append(dict(height=height, state=Path(sample['file']).stem,
                image=image_map[height, Path(sample['file']).stem], sourceReceipt=ref(receipt),
                siteEyeCm=eye.tolist(), siteForward=basis[0].tolist(), siteRight=basis[1].tolist(),
                siteUp=basis[2].tolist(), horizontalFov=sample['fov'], exposure=sample['exposure'],
                rockCProjectedVertexBounds= [xy.min(0).tolist(), xy.max(0).tolist()],
                projectionLimit='CPU projection of the source geometry; not a native object-ID mask or visibility proof.'))
    write(N / 'views.json', dict(task='MAIN579', views=views,
        sunSite=read(E / 'views.json').get('sunSite'),
        sourceConversion=dict(scale=scale, axes=axes, signs=signs, offsetCm=offset.tolist(), boundsErrorCm=error)))
    texture_root = P / 'candidate-material-rebuild-p0/textures'
    photos = [ref(texture_root / ('T_W14_RockPhoto_' + name + '.png')) for name in ('BC', 'N', 'ORM')]
    current_native = L / 'Content/World428/Finish568/Meshes/SM_W04_Mine_RockC.uasset'
    runtime = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp'
    env = read(L / 'Content/World428/Data/environment571.json')
    same_mesh = [x['id'] for x in env['instances'] if x['asset'].endswith('/SM_W04_Mine_RockC')]
    contract = dict(task='MAIN579', parentGoal='MAIN577', status='author-ready', date=now,
        playerProblem='The large old RockC above-left of the accepted mother rock still shows regularly spaced wrapping colour bands in ordinary approach views.',
        main=dict(instance='belt_mine/005', componentTag='belt_mine/005/finish568',
            activeVisualAsset='/Game/World428/Finish568/Meshes/SM_W04_Mine_RockC',
            native=ref(current_native), source=ref(source), assembly=actual,
            geometry=dict(triangles=len(geom['indices']), vertices=len(geom['vertices']), slots=geom['names'],
                protected='All vertices, normals, indices, material names/order, FBX metadata, hierarchy, bounds and UV layers other than UV0 remain byte-identical.',
                allowed='UV0 UV/UVIndex and their tangent/binormal arrays only; zero added triangles.'),
            visual='Remove uniform wrapping strata. Use irregular broad mineral tone, sparse discontinuous fractures and fine rough grain. Preserve the existing contour; no baked sun or overall brightening.',
            material=dict(parent='/Game/World428/RockMaterial578/Materials/M_W14_RockTwoScale',
                recipe=ref(P / 'candidate-material-rebuild-p0/data/material-recipe.json'),
                port=ref(E / 'normal-convention.json'), photos=photos,
                permitted='One private MI plus optionally one <=1024 RGBA linear BC7 macro texture; author-declared metre-based UV/detail scale. Reuse the three photo maps by path/SHA.',
                maximumExtraMipMiB=1.34, maximumTextureSamples=7, maximumTextureObjects=4,
                doNotChange=['MI_W13_RockMass', 'MI_W13_RockLoose', 'accepted mother-rock MI', 'shared parent graph', 'the three photo textures']),
            productionScope='Only this instance receives a new private visible mesh path after acceptance; existing query component remains. Do not replace the shared Finish568 asset.',
            sources= dict(runtime=ref(runtime), sourceBinding=ref(W13 / 'candidate-rocks-p0/binding.json')),
            suggestedAsset='/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC',
            outputSource=str(W13 / 'source-rockc-p1'), outputPackage=str(W13 / 'candidate-rockc-p1'),
            minimumDelivery=['one UV-only FBX', 'optional 1K macro', 'parameter recipe with physical scale', 'single-instance replacement/rollback', 'scope and reference SHA checks', 'two ordinary-size CPU comparison pairs at most']),
        views=ref(N / 'views.json'), ordinaryBaseline=ref(E / 'originals-for-claude.json'),
        backup=dict(kind='read-only reuse map; no new resources or renders',
            scope='RockB, RockMain, Boulder and 61 environment instances',
            sources=[ref(L / 'Content/World428/Data/environment571.json'), ref(W13 / 'candidate-rocks-p0/binding.json'), ref(runtime)],
            knownOtherRockCInstances=same_mesh,
            output='backup/reuse-scope.json: source/current asset/material/shared users; identify what a global replacement would affect, and the smallest isolated follow-up. No speculative new defects.'),
        attemptLimit=2,
        stop=['Accepted existing mother rock is closed; no re-render or new version.',
              'One successful normal-view version ends this stage.',
              'No visible benefit after two tries: retain old instance and stop.',
              'If scope requires geometry, light or shared graph changes, report the exact missing boundary without changing them.'],
        engineeringAcceptance=['Only new UV/TBN/material checks and native reopen.',
            'Same ordinary approach and berth poses at 720/1080; 8 images maximum. Early 720 failure ends captures.',
            'No visible repeat grid, atlas bleed or new lighting artifacts; contour and all other instances unchanged.',
            'Short motion check only if new aliasing is actually suspected; no unrelated economic/repair regression.'],
        protection=['No personal save access', 'Unity untouched', 'frozen source packages read-only', 'No scene movement/collision/route changes', 'No global asset overwrite'],
        authorFlags=dict(installed=False, unrealVerified=False, gpuVerified=False))
    contract_path=L / 'Docs/ArtContracts/ART-WORLD-13-rockc-material-main579.json'
    assert not contract_path.exists(), 'Review the existing dispatch instead of duplicating it'
    write(contract_path, contract)
    prompt='''请按 MAIN579 做砾环 RockC 的独立材质样段。先读 ArtRequests 顶部、《美术资源与优化清单》、ART-WORLD-13-rockc-material-main579.json 与 RockC579/views.json。MAIN578 母岩已通过并更新桌面，无需重渲或重包。

主项仅限 belt_mine/005/finish568 的 SM_W04_Mine_RockC。源用 WORLD13/candidate-rocks-p0/fbx/SM_W04_Mine_RockC.fbx，SHA 8f127bdb868a1936efecb9ac044b26aca62bb2eddbc20975f3b35b80f5ea7485。只改 UV0、对应切线和私有材质；顶点/法线/面数/槽名/轮廓/摆放/碰撞/光照保持。可见层由 ConfigureMineRock568 创建，不能只看 assembly 的 Placed 查询件，更不能覆盖 Finish568 共享件。

复用 MAIN578 的照片 BC/DirectX N/ORM，按路径与 SHA 引用，不复制。沿用已验两尺度父材质，只允许新增一个私有 MI 和一张 <=1024 线性 BC7 宏观图（若需要），增量显存 <=1.34 MiB；最多7采样/4纹理对象。明确米制 UV 和铺展参数。去掉等距环绕色带，改为粗糙岩面、稀疏断裂和有留白的大尺度变化；不烘太阳阴影、不靠提亮或密集裂纹。母岩图集不能未经重新映射直接套在 RockC 上。

新目录 source-rockc-p1 / candidate-rockc-p1 交一个 FBX、可选宏观图、配方、单实例替换/回退、范围检查和同机位前后对照。取 MAIN578 已验 after 作为背景，不用失败旧母岩。主看进近，靠泊只核接缝/重复；两组 CPU 前后最多四图，沿用低成本渲染、不做长片。最多两版，成功一版即停，无明确收益则停止；不能以变化像素数量代替目视判断。

备用只读盘点 RockB/RockMain/Boulder 和远景实例的共用网格、材质与最小替换范围，输出 backup/reuse-scope.json，不出资源、不重渲。母岩、所有其它实例、船体、台地、冻结包与玩法不动。作者三个标记保持 false，原生导入与桌面发布由工程负责。N374-01仍随下一实际UI-11交付，不混入本包。
'''
    (N / 'claude-prompt.txt').write_bytes(prompt.encode('utf-8'))
    current='''**当前有效状态（N578-04）**：第一版真实岩面材质已通过原生导入/重开和普通720/1080八张同位实拍，正式资产与桌面已更新到 MAIN578（b9a66842）。纹理颗粒和大块明暗改善；轮廓仍保持原状，周边旧岩条带另列。母岩本阶段收口，不用第二版；下方准备记录按时序保留。'''
    close='''MAIN578 发布收口 N578-04：candidate-material-rebuild-p0（db46843c）第一版通过，七个私有资产与母岩一行路径已安装，9920面/切削面/台地/查询碰撞及光照保持。普通720/1080自然到港、同位前后8原图与容器108项装配通过；表面颗粒与大块明暗较旧版明确改善，静帧不证明任意角度或连续运动无闪烁。桌面MAIN578 EXE b9a66842，原快捷方式字节及存档参数不变；未访问个人档，Unity/冻结包保持。回执ART-WORLD-14-rock-material-main578-review.json，原图RockMaterial578/originals-for-claude.json。无作者返修/重渲/重包，不消耗第二次尝试。工程安装回执的packagedWorld继承链接已改指本轮实际PAK核验，未重跑或改变游戏。

轮廓圆润、其它旧岩条带仍是独立限制，整体MAIN577不标完成。当前验收进程已结束；共享构建宿主仍供下一轮增量使用，不清空共用DDC/引擎缓存，不删除原图、候选、合成档、正式包或必要回退。'''
    next_block='''## MAIN579 · 单块 RockC 的条带材质替换（Codex，2026-11-16）

MAIN578母岩已实拍通过并更新桌面，本项不重开它。新实拍左上方旧RockC仍有环绕整块的规律色带，当前仅准belt_mine/005的私有可见层；周围环境实例继续原材质。源码ConfigureMineRock568确认可见层来自Finish568，assembly中的Placed是原query，不能混为源件。

已先在聊天给出完整Claude主备提示词。契约ArtContracts/ART-WORLD-13-rockc-material-main579.json；源SHA 8f127bdb、已装可见网格4754c2e9、MI 1e1c6f82；最新普通相机/原图SHA及CPU投影在RockC579/views.json。仅UV0/TBN、一个私有MI和可选1K宏观图；复用MAIN578三张照片贴图与既有父材质，零增面，不动轮廓/法线/摆放/碰撞/太阳/已验母岩。只影响此实例，不覆盖Finish568公共资产。

作者单写WORLD13/source-rockc-p1与candidate-rockc-p1，最多两版；一版成功即停，无收益两试停止。主要交付一个完整局部材质样段及最多两组CPU对照。备用只读RockB/RockMain/Boulder和环境61实例的共用关系与替换边界，不出新模型或无证据装饰。完整提示词RockC579/claude-prompt.txt。工程待候选冻结后只验新增UV/材质风险和普通两档必要实拍；不重复已过玩法或母岩。当前候选未交，无本项原生/GPU/安装通过，桌面仍为已验MAIN578。

'''
    for doc in (L / 'Docs/ArtRequests.md', A / 'docs/并行开发.md'):
        header='## MAIN578 · 真实岩面参考驱动的母岩材质重做（Codex，2026-11-16）\n\n'
        replace_once(doc, header, header+current+'\n\n')
        md.insert_before(doc, '## MAIN577 · 正常视距去除橡皮泥感：母岩断裂与设备接合样段（Codex，2026-11-15）', close, identity='MAIN578 发布收口 N578-04：')
        md.insert_before(doc, header.rstrip(), next_block, identity='## MAIN579 · 单块 RockC 的条带材质替换')
    checklist=L / 'Docs/美术资源与优化清单.md'
    lines=checklist.read_text('utf-8').splitlines()
    old=next(x for x in lines if x.startswith('| 1 | 母岩迎进近面'))
    new='| 1 | 母岩迎进近面及自然/切削纹理尺度；备用北侧破碎机—输送机接合 | 旧P1/P2与r11拒装保持；MAIN578真实岩面第一版db46843c已通过原生重开/普通720与1080八张对照，桌面MAIN578发布。自然面UV/私有材质改善颗粒与大块明暗，9920面轮廓、切面、台地、查询碰撞、光照不变；不需第二版。设备接合和基座既有验收复用。新增MAIN579只处理进近左上RockC规律色带，复用三张照片贴图、一个私有MI/可选1K宏观图，单实例且零增面，最多两版；备用只读共用关系。整体质感目标仍在推进 |'
    replace_once(checklist,old,new)
    write(N / 'preparation.json',dict(task='MAIN579',status='awaiting-author-candidate',
        contract=ref(contract_path),views=ref(N/'views.json'),source=ref(source),
        triangles=len(geom['indices']),vertices=len(geom['vertices']),slots=geom['names'],
        otherEnvironmentRockCInstances=len(same_mesh),runtimeBasis=ref(runtime),
        testsRepeated=False,newEngineRun=False,personalSaveAccessed=False,
        next='Receive one frozen author candidate; reuse MAIN578 ordinary baseline, do not recapture it now.'))
    write(E/'cleanup-review.json',dict(task='MAIN578',scope='Current completed stage only',
        removedBytes=0,reason='Shared incremental host and shader cache remain useful to MAIN579; ordinary/current/rollback packages and all original evidence retained. No dedicated disposable directory identified in this closeout.',
        personalSaveAccessed=False,unrealEngineFilesTouched=False))
    print(json.dumps(dict(stage578='accepted-installed',stage579='author-ready',
        triangles=len(geom['indices']),vertices=len(geom['vertices']),
        viewProjection=[dict(height=v['height'],state=v['state'],bounds=v['rockCProjectedVertexBounds']) for v in views],
        otherEnvironmentRockCInstances=len(same_mesh)),ensure_ascii=False))


if __name__ == '__main__':
    main()
