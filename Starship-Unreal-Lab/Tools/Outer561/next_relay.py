"""Queue the authorized relay art stage after MAIN563, with frozen source identities."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ref(p):
    return dict(path=str(p), sha256=sha(p))


def main():
    target = L / 'Docs/ArtContracts/ART-WORLD-12-silent-relay-surfaces-main565.json'
    assert not target.exists()
    baseline = L / 'Automation/Evidence/Station559/outer-reuse-review.json'
    old = read(baseline)
    assert old['passed']
    main_ids = {f'silent_relay/{i:03d}' for i in (0, 2, 3, 4, 5, 6)}
    rows = []
    spec = importlib.util.spec_from_file_location('relay_source', Path(__file__).with_name('review.py'))
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    for row in old['sites']['silent_relay']:
        if row['id'] not in main_ids | {'silent_relay/001'}:
            continue
        src = Path(row['source']['path'])
        assert sha(src) == row['source']['sha256']
        assert sha(Path(row['native']['path'])) == row['native']['sha256']
        q = helper.unpack(src)
        uv_only = row['id'] in {'silent_relay/001', 'silent_relay/004', 'silent_relay/005', 'silent_relay/006'}
        rows.append(dict(id=row['id'], source=row['source'], installed=row['native'], activeAsset=row['activeAsset'],
            assembly=row['originalAssembly'], triangles=len(q['tris']), slots=q['names'],
            uvLayers=[helper.k.value(x.one('Name').props[0]).decode() for x in q['g'].find('LayerElementUV')],
            rawBoundsCm=[q['vertices'].min(0).tolist(), q['vertices'].max(0).tolist()],
            group='main' if row['id'] in main_ids else 'backup',
            geometry='unchanged; UV/material only' if uv_only else 'limited details strictly inside each original closed solid; retain thin open pieces'))
    restore = A / 'artifacts/gameplay-art/ART-WORLD-06-relay-restoration-v1/candidate-p0/fbx/SM_W06_Relay_ArrayRestored.fbx'
    asset = L / 'Content/Relay435/Meshes/SM_W06_Relay_ArrayRestored.uasset'
    previous = read(L / 'Automation/Evidence/Relay435/assets/create.json')
    assert sha(asset) == previous['assets'][asset.relative_to(L).as_posix()]
    q = helper.unpack(restore)
    assert len(q['tris']) == previous['triangles'] and q['names'] == previous['slots']
    rows.append(dict(id='silent_relay/004/restored', source=ref(restore), installed=ref(asset),
        activeAsset='/Game/Relay435/Meshes/SM_W06_Relay_ArrayRestored',
        assembly=next(x['assembly'] for x in rows if x['id'] == 'silent_relay/004'),
        triangles=len(q['tris']), slots=q['names'],
        rawBoundsCm=[q['vertices'].min(0).tolist(), q['vertices'].max(0).tolist()],
        group='main', geometry='unchanged; UV/material only',
        visibleWhen='WFRelayProject::Online(economy); same transform as original 004; original query collider retained'))
    assert len(rows) == 8 and len({x['source']['path'] for x in rows if x['group'] == 'main'}) == 4
    photo_index = L / 'Automation/Evidence/Relay435/originals-for-claude.json'
    photos = [x for x in read(photo_index)['images'] if x['height'] == 720 and x['state'] in ('relay-before', 'relay-restored')]
    for x in photos:
        assert sha(Path(x['path'])) == x['sha256']
    p0 = A / 'artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0'
    contract = dict(task='MAIN565', status='queued_after_MAIN563_both_items_delivered_or_stopped',
        longTermStage=4, currentDesktop=ref(L / 'Automation/Evidence/Outer564/desktop-installation.json'),
        goal='Readable abandoned relay structure and one repaired array; retain damage history rather than repainting the whole station as new.',
        scope=dict(main=sorted(main_ids) + ['silent_relay/004/restored'], backup=['silent_relay/001'], parts=rows),
        limits=dict(main=dict(newPBRsets=1, maxTexture=2048, maxPrivateMI=4, maxNetAddedTriangles=3000, maxCPUBeforeAfterPairs=2),
                    backup=dict(geometryChange=False, preferMainTextures=True, maxTexture=1024, channels=['BC', 'ORM'], maxPrivateMI=1, maxCPUBeforeAfterPairs=1),
                    attemptsPerItem=2),
        references=dict(reuse=read(L / 'Docs/ArtContracts/ART-WORLD-10-outer-hub-exterior-main561.json')['reuse'],
                        originalSiteViews=[x for x in read(p0 / 'data/export.json')['frames'] if x['site'] == 'silent_relay'],
                        originalViewSource=ref(p0 / 'data/export.json'), previousNativeIndex=ref(photo_index), previousNativeImages=photos,
                        photoScope='Historical MAIN435 ordinary views directly inspected for scope; not candidate visual acceptance.'),
        currentAssembly=ref(L / 'Content/World428/Data/assembly.json'),
        runtimeSources=[ref(L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private' / x)
                        for x in ('WayfarerOuterArt.cpp', 'WayfarerRelayProject.cpp')],
        integration=dict(destination='/Game/World428/Finish565/', nativeRule='Raw imported (x,-y,z), then existing runtime +90 yaw once -> piece local (y,x,z); original instance pose once.',
            scope='Private visuals on silent_relay only. Existing original query components remain. 004 and restored visual follow the existing Online branch, 005/006 stay damaged.',
            engineOwner='Codex', restoredOriginalAssetRetained=True),
        preserve=['Silhouettes, footprint, old damage holes, source bounds/pivots/slot names and order/UV channel count/instance transforms.',
                  'All unlisted reused dishes/masts/radiators/service modules, debris007-016, buoys017-022, ship and berth.',
                  'Existing glass, lit faces, shared materials, lights/exposure, colliders, routes, Online timing, saves, Unity and frozen packages.'],
        presentation=['Faded calm panels, dark supports and restrained edge wear; no emissive, new light, text, animated machinery or invented recovery states.',
                      'Recovered array uses visibly serviceable panels within its existing silhouette, while the old structure and the two adjacent broken arrays remain worn.',
                      'At 800m+ the array is almost edge-on. Preserve orientation, do not claim distant state readability or compensate with arbitrary brightness.',
                      'Prefer the frozen source UV/material reuse where it is sufficient. Open thin sheets stay geometrically unchanged.'],
        delivery=dict(directory='Starship-Interior/artifacts/gameplay-art/ART-WORLD-12-silent-relay-surfaces-v1',
                      items=['Editable source', 'Separate minimal frozen main and backup', 'bindings/rollback path and SHA',
                             'UV-only byte/node comparison, original-solid containment for actual geometry edits',
                             'At most two main paired CPU views plus one backup pair at720; author verification flags false']),
        stop='Two justified attempts per item, stop if no normal-view benefit. No long movies, no repeat north/mining checks, no author remake of passed packages.')
    target.write_bytes((json.dumps(contract, ensure_ascii=False, indent=2) + '\n').encode())
    prompt = '''MAIN565：寂静中继站恢复前后完整外观样段，接在MAIN563主项与备用交付/明确停止之后，不中断当前砾环制作。
先读ArtRequests、文案必读、美术清单和ART-WORLD-12-silent-relay-surfaces-main565.json。
主项000/002–006回收支架、主梁、三块破损阵列，加Relay435恢复阵列，共四种网格。破损/恢复阵列只改UV和私有材质；支架主梁仅原闭合实体内有限细化。保留轮廓/破口/姿态，褪色涂装、支架和维修板块有层次；恢复只让004已修阵列不同，005/006仍破损，整站不翻新。≤2048一套PBR、4MI、+3000三角；无灯/发光/动画/文字/新玩法。
独立备用001破损平台：零几何，保留缺口与断面，优先复用主纹理；确需新制≤1024 BC/ORM、1MI。
契约锁源/现装SHA/装配和历史原图；Online由工程读取现有字段，不新增状态。其它天线/散落物/航标/灯光曝光/原碰撞/船体/航路/存档/Unity与冻结包不动。
WORLD12新目录分主项与备用交可编辑源、绑定回退、几何差异及原实体包含证据。最多主项2组/备用1组720p CPU前后图，每项2次有依据尝试，无收益停止。远处侧立难辨不改朝向、不任意提亮、不重渲长片。作者三个标记false。MAIN561/北辰已通过无需返修或重包。
'''
    target.with_name(target.stem + '-prompt.txt').write_bytes(prompt.encode())
    block = '''## MAIN565 · 寂静中继完整外观范围就绪，接在砾环之后（Codex，2026-11-15）

长期目标第4阶段排队，已先在聊天给完整提示词；不打断MAIN563设备组/岩壁，也不要求重做MAIN564。主项silent_relay/000、002–006与Relay435恢复阵列，四种网格七视觉状态实例；破损/恢复阵列只UV材质，支架/主梁限原闭合实体内，≤2048一套PBR/4MI/+3000三角。独立备用001破损平台零几何、优先复用，最多1024 BC/ORM/1MI。

契约ART-WORLD-12-silent-relay-surfaces-main565.json锁源/现装SHA、装配、历史恢复前后原图与Online来源。先读过MAIN435真实720图；恢复仍仅004切换，原查询碰撞保留，005/006与其它废站结构继续受损，800m外侧立难辨不改朝向/任意加亮。北辰/砾环已过内容、其它天线/散落物/航标、灯光/曝光、原碰撞、航路/玩法/存档/Unity/冻结包保持。

Claude完成MAIN563两项后可直接开始WORLD12新目录；每项两次有依据尝试，主最多2组备用1组720 CPU前后图，无正常视距收益即停。工程当前桌面已验MAIN564；此为依赖准备和下一阶段派工，非候选交付、原生或GPU通过，不占作者当前源。

'''
    for p in (L / 'Docs/ArtRequests.md', A / 'docs/并行开发.md'):
        md.insert_before(p, '## MAIN564 · 北辰进近与泊位通过并发布', block, identity='## MAIN565 · 寂静中继完整外观范围就绪')
    p = L / 'Docs/美术资源与优化清单.md'
    raw = p.read_bytes()
    s = raw.decode('utf8')
    lines = s.splitlines()
    indices = [i for i, line in enumerate(lines) if line.startswith('| 4 寂静中继')]
    assert len(indices) == 1
    lines[indices[0]] = '| 4 寂静中继 | 现有受损结构、恢复阵列与破损平台，保留损伤历史 | MAIN565来源与边界已齐；排在MAIN563两项交付之后，四种主网格/一平台备用；现有Online不变 |'
    md.atomic_write(p, md.crlf('\n'.join(lines) + '\n'), expected=raw)
    print('MAIN565 queued contract:', sha(target))


if __name__ == '__main__':
    main()
