"""Lock MAIN568 author scope and evidence; no game, asset or save writes."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
G = L.parent
A = G / 'Starship-Interior/artifacts/gameplay-art'
E = L / 'Automation/Evidence/Rock568'
C = L / 'Docs/ArtContracts/ART-WORLD-13-belt-mine-rocks-main568.json'
sys.path.insert(0, str(L / 'Tools/Workflow'))
import shared_markdown as md


def read(p):
    return json.loads(p.read_bytes())


def ref(p):
    return dict(path=str(p.resolve()), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def save(p, obj):
    assert not p.exists(), p
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def main():
    assert not C.exists(), 'Existing contract must be reviewed, not overwritten'
    source = A / 'ART-WORLD-04-outer-belt-v1/staging-p0'
    author = A / 'ART-WORLD-13-belt-mine-rocks-v1'
    assert not author.exists(), 'Check current author ownership before dispatch'
    spec = importlib.util.spec_from_file_location('fbx568', A / 'ART-WORLD-10-outer-hub-exterior-v1/candidate-main-p0/source/k6_fbxio.py')
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    assembly = read(L / 'Content/World428/Data/assembly.json')
    metadata = read(source / 'data/assembly.json')['sites']['belt_mine']['pieces']
    main_ids = [5, 6, 7, *range(13, 20)]
    backup_ids = [8, 9]
    rows, meshes = [], {}
    for row in assembly['pieces']:
        if row['id'] not in {f'belt_mine/{i:03d}' for i in main_ids + backup_ids}:
            continue
        name = row['asset'].rsplit('/', 1)[-1]
        rows.append(dict(group='backup' if row['id'].endswith(('/008', '/009')) else 'main', assembly=row, mesh=name))
        if name in meshes:
            continue
        path = source / 'fbx' / (name + '.fbx')
        d = fbx.read(path)
        objects = next(x for x in d['top'] if x.name == 'Objects')
        geom = objects.one('Geometry')
        ix = fbx.value(geom.one('PolygonVertexIndex').props[0])
        verts = fbx.value(geom.one('Vertices').props[0]).reshape(-1, 3)
        tri = int((ix < 0).sum())
        assert len(ix) == 3 * tri
        slots = [fbx.value(x.props[1]).split(b'\0')[0].decode() for x in objects.find('Material')]
        expected = next(x for x in metadata if x['piece'] == name)
        assert tri == expected['triangles'] and slots == expected['slots']
        normal = geom.one('LayerElementNormal')
        meshes[name] = dict(source=ref(path), installed=ref(L / 'Content' / (row['asset'][6:] + '.uasset')),
            activeAsset=row['asset'], vertices=len(verts), triangles=tri, slots=slots,
            normalMapping=fbx.value(normal.one('MappingInformationType').props[0]).decode(),
            normalReference=fbx.value(normal.one('ReferenceInformationType').props[0]).decode(),
            uvLayers=[fbx.value(x.one('Name').props[0]).decode() for x in geom.find('LayerElementUV')],
            boundsRawFbxCm=[verts.min(0).tolist(), verts.max(0).tolist()], axisWitnesses=expected['axisWitnesses'])
    assert len(rows) == 12 and len(meshes) == 6
    prior = read(L / 'Automation/Evidence/Mine566/originals-for-claude.json')
    images = [x for x in prior['images'] if x['state'].endswith('-after')]
    assert len(images) == 6
    for x in images:
        assert ref(Path(x['path']))['sha256'] == x['sha256']
    views = [dict(id='arrival', eyeUeCm=[-26000,-2600,2400], targetUeCm=[3000,5200,1700], fovH=62, role='进近走廊参考；不能只靠总览证明正常游玩收益'),
             dict(id='berth-north', eyeUeCm=[-3800,1500,500], targetUeCm=[0,10000,2200], fovH=62, role='主要正常泊位视距验收'),
             dict(id='overview', eyeUeCm=[-25000,-31000,21000], targetUeCm=[800,7000,2600], fovH=50, role='辅助总览，不能单独充当正常视距通过')]
    reused = [A / 'ART-WORLD-04-outer-belt-v1/candidate-material-p1/data/bindings.json',
              A / 'ART-WORLD-11-belt-mine-worksite-v1/candidate-cutface-p0/binding.json',
              A / 'ART-WORLD-10-outer-hub-exterior-v1/candidate-decks-p0/binding.json',
              L / 'Content/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior.uasset',
              L / 'Content/World428/Finish563/MI_W11_CutFace.uasset',
              L / 'Content/World428/Finish561/MI_W10_Deck.uasset']
    for folder, pattern in [(A/'ART-WORLD-04-outer-belt-v1/candidate-material-p1/textures','T_W04_Rock_*.png'),
                            (A/'ART-WORLD-10-outer-hub-exterior-v1/candidate-decks-p0/textures','T_W10_Deck_*.png')]:
        found = sorted(folder.glob(pattern)); assert found, folder
        reused.extend(found)
    installed = read(L / 'Automation/Evidence/Relay567/normal-r2/installed.json')
    contract = dict(task='MAIN568', status='author-ready; goal active; not installed',
        goal='砾环大面积原岩与作业平台表面升级；正常泊位/进近有可见收益，保持全部轮廓与已有功能。',
        baseline=dict(release='MAIN567 r2', executableSHA256='ca3561ecfc95fd914fa2032e1399bcfab846a603f1a71c82fcf8593069077a49',
                      receipt=ref(L/'Automation/Evidence/Relay567/normal-r2/installed.json'),
                      completedScope=ref(L/'Docs/ArtContracts/ART-ART-GOAL-main567-closeout.json')),
        scope=dict(main=[f'belt_mine/{i:03d}' for i in main_ids], backup=[f'belt_mine/{i:03d}' for i in backup_ids], instances=rows, meshes=meshes),
        appearance=dict(main=['保持原形；用大尺度岩性块、断裂方向与粗糙度破除光滑均色，细节法线只在近距补充。',
                             '先复用W04岩面/MAIN566切岩材质作为色调起点；不修改已安装切岩面。共享图集必须给主岩/侧岩/小石不同UV区域和适合的世界尺度。',
                             '主岩尺度约236米；不能用几厘米噪点/重复条纹冒充宏观结构，不画黑色网格裂缝，不烘死太阳阴影。',
                             '保留日照/阴影轮廓、黄褐设备的主次；灰度也需可辨岩性分区，禁止发光或金属矿脉。'],
                        backup=['两块平台用原子化板块、抗磨面和设备邻接的少量矿尘建立尺度，不铺满噪点、箭头或新文字。',
                                '优先复用MAIN564地坪私有图；不改北辰实例。既有主泊位板/黄线和几何高度保持。']),
        limits=dict(main=dict(maxNewPBRsets=1,maxTextureSize=2048,maxPrivateMI=2,maxCPUPairs=2),
                    backup=dict(maxNewTextureSets=1,maxTextureSize=1024,channels=['BC','ORM'],maxPrivateMI=2,maxCPUPairs=1),
                    netAddedTriangles=0, geometryChanges=False, attemptsPerItem=2, longRenders=False),
        invariants=['Only UV0/UVIndex and matching tangent/binormal layers may change in FBX. Keep positions, indices, authored normals, model transforms, materials/slot order, all other UV channels and bounds identical.',
                    'Native normal mapping differs between source meshes: preserve actual mapping/reference, do not force ByPolygonVertex or flatten smooth normals.',
                    'Keep exact assembly and original query collider. Private visual replacement only for the listed belt_mine instances; no shared material edit.',
                    'No displacement, WPO, POM or Nanite; import normals, recalculate tangents for new UV0. DirectX normals without green flip; BC sRGB/Default, ORM linear/Masks, N Normalmap.',
                    'Preserve MAIN563/566 equipment and CutFace, all other rocks/sites, ship, service modules, buoys, lights/exposure, routes, gameplay, personal saves, Unity and frozen packages.'],
        nativeRule='Raw FBX imports (x,-y,z), runtime adds +90 yaw once then original instance axes/scale/location. Raw vertices are not final world coordinates.',
        materialParent='/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior',
        reuse=[ref(p) for p in reused],
        references=dict(index=ref(L/'Automation/Evidence/Mine566/originals-for-claude.json'),images=images,views=views,
                        viewSource=ref(L/'Tools/Mine563/observer.inl'),
                        note='MAIN566 ordinary rendered originals, not new MAIN568 pictures. Components/materials in this new scope remained unchanged through MAIN567. CPU previews must preserve installed yellow machinery, existing CutFace and camera/exposure.'),
        runtimeSources=[ref(L/'Content/World428/Data/assembly.json'),ref(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp')],
        authorDirectory=str(author), authorOutputs=['source-main-p0','candidate-rocks-p0','source-backup-p0','candidate-decks-p0'],
        minimumDelivery=['Editable source; frozen candidate with SHA256SUMS; per-asset FBX identity excluding UV0/tangents; texture/slot bindings, shared/private boundaries, actual source/installed SHA and rollback.',
                         'Reference reused textures/images by original path and SHA; do not copy them. Include physical texture scale, mip/UV seam note and compressed memory estimate.',
                         'Main at most two 720p CPU before/after pairs; backup one pair. No extra angle or clip for completion count. Author flags remain false.'],
        engineeringAcceptance=['Incremental package/source identity once, isolated native import/reopen, slot/UV/normal continuity and unchanged query collision; unchanged checks reused.',
                               'One ordinary candidate, 720p/1080p fixed arrival/berth/overview before-after, maximum12 originals total across both deliverables. Same camera, sun, exposure and installed machinery.',
                               'Must visibly improve normal arrival or berth, not only an enlarged crop or overview; avoid visible UV stretch, tiling, bright metal rock, mip bleed or moving sparkle. Only add short motion observation if a specific shimmer risk appears.',
                               'If improved, targeted install and desktop program update with existing save arguments; no repeated full trade/repair/route regression for UV/material-only changes.'],
        stop='Each item at most two justified attempts. No normal-distance improvement -> document and do not install. Both dispositions plus necessary engineering acceptance close this goal; no automatic whole-system expansion.',
        authorFlags=dict(installed=False,unrealVerified=False,gpuVerified=False))
    save(C,contract)
    prompt='''MAIN568：砾环原岩与作业平台表面升级。先读 ArtRequests 最新 MAIN、《玩家界面文案必读》、《美术资源与优化清单》和 Docs/ArtContracts/ART-WORLD-13-belt-mine-rocks-main568.json。
主任务：RockMain/RockB/RockC/Boulder，belt_mine/005–007、013–019。全部几何、轮廓、法线、槽序、轴心/装配/碰撞不变，只改UV0及匹配切线，私有BC/N/ORM。先大尺度岩性和裂隙，再克制的细节法线，解决光滑灰块；最多一套2048、两个MI。先看契约原图，复用旧W04岩面作起点；不能仅放大现有重复纹理、堆细噪点、烘黑裂缝或靠提曝光取巧。
独立备用：008/009 DeckSouth/DeckNorth，零几何，只UV0/表面材质；板块、抗磨面和少量矿尘建立尺度，保持原泊位与标线。优先复用MAIN564地坪；必要时最多1024 BC/ORM一套、两个私有MI。
MAIN566设备与CutFace、其它地点、船体、灯光曝光、航路、玩法/存档/Unity和冻结包不动。原法线映射在不同FBX里不同，保持原值，不强制扁平法线；坐标只按原导入+运行时一次转换。
新目录ART-WORLD-13-belt-mine-rocks-v1；主备分包，源可编辑。源件/现装SHA、装配/槽、机位及6张原生基线都已在契约锁定，复用文件只引用路径/SHA。主最多两组、备一组720 CPU前后图，保留当前已安装设备色彩；不要重拍旧包/长片。每项最多两次有依据尝试，正常视距无收益就停，不强行出改善结论。
交绑定、UV增量身份/三角/法线不变证明、回退、显存估算、CPU图与限制。三个作者标记false。工程做隔离原生/普通两档实拍，有实际收益才安装桌面。两项交齐后停止，不继续扩全矿区；N374-01仍随实际UI-11交付。'''
    E.mkdir(parents=True,exist_ok=True)
    (E/'claude-prompt.txt').write_bytes(prompt.encode('utf-8'))
    block='''## MAIN568 · 砾环大岩体与作业平台表面升级（Codex，2026-11-15）

用户要求下一阶段优先正常游玩可见收益，保留轮廓、不重磨已过内容；已先在聊天给完整Claude主备提示词并建立active目标。MAIN567五阶段保持完成，桌面仍MAIN567 r2，本轮仅定范围，不重新封包。

已直接查看MAIN566普通720的总览/北泊位和MAIN567实际进近图：采掘设备已可辨用途，大岩体仍为光滑均色，且在泊位后方占幅很大；两块作业平台尚为平色。选主项005–007、013–019（RockMain/B/C/Boulder，4网格10实例），独立备用008/009（2平台）。只UV0/匹配切线/私有材质，零几何；主≤2048一套PBR/2MI，备优先复用≤1024 BC/ORM/2MI。源法线映射按实际锁定，不强制旧解析器的ByPolygonVertex假设。

契约ART-WORLD-13-belt-mine-rocks-main568.json锁六源件/现装SHA、12实例装配、槽序、正常机位与MAIN566两档6张原图；原设备/CutFace、共享材质、其它地点、轮廓/碰撞/航路/灯光曝光/玩法/个人档/Unity和冻结包不变。作者占用新WORLD13源和候选目录；主备各最多两次，CPU主两组/备一组720对照，无收益即停；工程只验增量，合并最多三机位两档12原图，有收益才安装桌面，不重复全货运维修航线。

给Claude：完整可复制提示词在Automation/Evidence/Rock568/claude-prompt.txt，按契约可直接开工。两项交齐后停止，无需返修MAIN562–567、重渲或重包；N374-01仍随实际UI-11。当前作者候选未到，不能把范围核对当作资源/原生/GPU通过。
'''
    anchor='## MAIN567 · 外缘三地点美术目标完成，桌面已更新（Codex，2026-11-15）'
    md.insert_before(L/'Docs/ArtRequests.md',anchor,block,identity='## MAIN568 · 砾环大岩体与作业平台表面升级')
    md.insert_before(G/'Starship-Interior/docs/并行开发.md',anchor,block,identity='## MAIN568 · 砾环大岩体与作业平台表面升级')
    checklist=L/'Docs/美术资源与优化清单.md'
    old=checklist.read_bytes()
    oldline='当前阶段：MAIN559外缘三地点长期美术目标五阶段完成，桌面MAIN567；作者主备收口，无需重渲重包。'
    newline='当前阶段：MAIN568砾环大岩体与作业平台表面升级，目标active、作者制作待交；MAIN559五阶段保持完成，桌面MAIN567。'
    assert old.count(oldline.encode())==1
    md.atomic_write(checklist,old.replace(oldline.encode(),newline.encode()),expected=old)
    target='## 当前长期目标 · MAIN559 外缘三地点完整航线（用户确认，2026-11-15）'
    new='''## 当前阶段目标 · MAIN568 砾环原岩与作业平台（用户确认，2026-11-15）

主项四种原岩10实例，独立备用两平台；全几何/轮廓/法线/碰撞/装配不变，仅UV0/私有PBR。正常进近/泊位能辨岩性与作业面尺度，原黄色设备和已验切岩面保持。完整范围、源SHA和机位见ArtContracts/ART-WORLD-13-belt-mine-rocks-main568.json；提示词先在聊天给出。每项两次尝试，主最多两组/备一组CPU对照；工程增量导入及普通两档最多12原图，有收益才桌面安装，无收益拒装收口。不重跑MAIN562–567或无关玩法。

| 阶段 | 状态 |
|---|---|
| 来源/基线与主备制作边界 | 已锁定；Claude可开工 |
| 主项原岩、备用平台候选 | 等待作者交付；作者标记均应false |
| 增量验收、隔离导入/重开 | 候选到齐后进行 |
| 普通两档对照、安装/拒装及桌面收口 | 未进行；当前桌面MAIN567保持 |

'''
    md.insert_before(checklist,target,new,identity='## 当前阶段目标 · MAIN568 砾环原岩与作业平台')
    save(E/'scope-check.json',dict(passed=True,contract=ref(C),sourceMeshCount=len(meshes),instanceCount=len(rows),
        baselineImagesVerified=len(images), normalMappings={n:m['normalMapping'] for n,m in meshes.items()},
        authorCandidateReceived=False,gameBuildPerformed=False,gpuPerformed=False,personalSaveAccessed=False,
        frozenFilesWritten=False,unityChanged=False,
        note='Only read actual source FBX/installed assets and existing images; this is scope preparation, not acceptance of a new candidate.'))
    print(json.dumps(dict(contract=ref(C),meshes=len(meshes),instances=len(rows),status='author-ready'),ensure_ascii=False))


if __name__=='__main__':
    main()
