"""Read-only MAIN531 scope review and bounded MAIN533 author dispatch."""
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1'
PKG = ART / 'candidate-current-surfaces-p0'
OUT = LAB / 'Automation/Evidence/Meadow533'
SOURCE = LAB / 'SourceData/RuntimeWorld'
IDS = ['wpart_01475', 'wpart_01480', 'wpart_01481', 'wpart_01483']
sys.dont_write_bytecode = True
sys.path.insert(0, str(PKG / 'source'))
import k6_fbxio as K
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
import shared_markdown as shared


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ref(p):
    return {'path': p.relative_to(ROOT).as_posix(), 'sha256': sha(p)}


def save(p, data):
    if p.exists():
        raise RuntimeError('Review existing record before replacing: ' + str(p))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def geometries(p):
    d = K.read(p)
    o = next(x for x in d['top'] if x.name == 'Objects')
    c = next(x for x in d['top'] if x.name == 'Connections')
    models = {K.value(x.props[0]): K.value(x.props[1]).split(b'\x00')[0].decode()
              for x in o.kids if x.name == 'Model'}
    geos = {K.value(x.props[0]): x for x in o.kids if x.name == 'Geometry'}
    return {models[K.value(x.props[2])]: geos[K.value(x.props[1])] for x in c.kids
            if K.value(x.props[1]) in geos and K.value(x.props[2]) in models}


def main():
    assert not (OUT / 'dispatch-verification.json').exists(), 'Already recorded'
    OUT.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for line in (PKG / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.lstrip('*')
        p = (PKG / name).resolve()
        assert p.is_relative_to(PKG.resolve())
        assert sha(p) == digest, name
        hashes[name] = digest
    inputs = read(PKG / 'data/sources.json')['inputs']
    for item in inputs:
        assert sha(ROOT / item['path']) == item['sha256'], item['path']
    original = K.read(SOURCE / 'FBX/batch_008.fbx')
    candidate = K.read(PKG / 'fbx/batch_008.fbx')
    changed = []

    def compare(a, b, path=''):
        assert len(a) == len(b), path
        counts = {}
        for x, y in zip(a, b):
            assert x.name == y.name and x.sentinel == y.sentinel, path
            idx = counts.get(x.name, 0)
            counts[x.name] = idx + 1
            here = f'{path}/{x.name}[{idx}]'
            if x.props != y.props:
                changed.append(here.lstrip('/'))
            compare(x.kids, y.kids, here)

    compare(original['top'], candidate['top'])
    assert sorted(changed) == sorted(read(PKG / 'data/fbx-diff.json')['changedRecords'])
    assert len(changed) == 4
    assert all('/Geometry[81]/' in p for p in changed)

    # Reconstruct original wall_structure + skin formula, not author geometry claims.
    outline = np.array([[26,-6],[24,-22],[38,-34],[78,-42],[103,-32],
                        [119,-19],[110,2],[72,9],[43,4]], dtype=float)
    center = outline.mean(0)
    bottom, top = -10.6, 8.6
    belt = bottom + (top-bottom)*.28
    expected = []
    for i, p in enumerate(outline):
        q = outline[(i+1) % len(outline)]
        n = np.array([q[1]-p[1], p[0]-q[0]])
        n /= np.linalg.norm(n)
        if n @ ((p+q)*.5-center) < 0:
            n = -n
        start, end = p+n*.045, q+n*.045
        count = max(1, math.ceil(np.linalg.norm(q-p)/11))
        for j in range(count):
            left = start+(end-start)*(j+.012)/count+n*.025
            right = start+(end-start)*(j+.988)/count+n*.025
            g = np.array([[left[0],belt+.44,left[1]], [right[0],belt+.44,right[1]],
                          [right[0],top-.36,right[1]], [left[0],top-.36,left[1]]])
            expected.append((i, j, g[:, [2,0,1]] * [-1,-1,1]))
    pool = {p['id']: p for p in read(LAB/'Automation/Evidence/Meadow531/current-parts.json')['parts']}
    bindings = read(SOURCE/'bindings.json')
    moving = {x for h in bindings['hangars'] for x in [*h['leaves'], h['warehouse']]}
    nodes = {p['id']: p for p in bindings['nodes']}
    proof = []
    geometry = {}
    for name in ['batch_008.fbx', 'batch_009.fbx']:
        geometry.update(geometries(SOURCE/'FBX'/name))
    for ident in IDS:
        g = geometry[ident]
        v = np.unique(K.value(g.one('Vertices').props[0]).reshape(-1,3), axis=0)
        err, edge, division = min((float(np.linalg.norm(v[:,None,:]-w[None,:,:], axis=2)
                                       .min(axis=1).max()*100), i, j) for i,j,w in expected)
        assert len(v) == 4 and err < .002
        actor = next(a for a in bindings['actors'] if a['actor'] == ident)
        chain, node = [], actor['node']
        while node:
            row = nodes[node]
            assert row.get('source') not in moving
            chain.append({'id': node, 'source': row.get('source')})
            node = row['parent']
        assert actor['kind'] == 'visual' and not actor['blocksPawn'] and not actor['blocksCamera']
        proof.append({'id': ident, 'wallEdge': edge, 'division': division,
                      'maxCornerErrorCm': err, 'runtimeActor': actor, 'ancestry': chain,
                      'decision': 'fixed station wall skin; not a hangar/warehouse door'})
    proof_file = OUT/'wall-identity.json'
    save(proof_file, {'method': 'Independent reconstruction of original station wall formula and runtime parent/door bindings',
                     'sources': [ref(ROOT/'Starship-Interior/src'/f) for f in ['station_blockout.gd','station_wall.gd']],
                     'runtime': [ref(SOURCE/'bindings.json'), ref(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorld.cpp')],
                     'parts': proof, 'passed': True})
    review = {'task': 'MAIN533 limited source review of MAIN531',
              'package': ref(PKG/'SHA256SUMS.txt'), 'files': len(hashes)+1,
              'sourceReferencesVerified': len(inputs), 'changedFbxRecords': changed,
              'decision': 'Source identity and four-array scope pass. No third FreightCore attempt. Native/current C03 benefit still pending.',
              'visual': 'Viewed both CPU images: small wall rhythm improvement at upper left; most frame occupied by conservative ship box. Not current C03 or GPU evidence.',
              'visibilityLimit': 'Conservative box occluder and historical cameras; pixel counts not exact current ship visibility.',
              'authorRepairRequired': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
              'images': [ref(p) for p in sorted((PKG/'views').glob('*.png'))]}
    review_file = LAB/'Docs/ArtContracts/ART-WORLD-07-main531-source-review.json'
    save(review_file, review)
    manifest = read(SOURCE/'import-manifest.json')
    backup_ids = [f'wpart_{n:05}' for start in (2189,2233,2277) for n in range(start,start+8)]
    backup_rows = [p for p in manifest['parts'] if p['id'] in backup_ids]
    assert len(backup_rows) == 24
    backup_file = OUT/'greenhouse-seeds.json'
    save(backup_file, {'source': ref(SOURCE/'import-manifest.json'), 'parts': backup_rows,
                      'meaning': '24 source-envelope seeds for three current greenhouse shells and glazed roof strips, not a full brace inventory or runtime recovery proof.',
                      'originalGenerator': ref(ROOT/'Starship-Interior/src/meadow_station.gd')})
    contract_inputs = [proof_file, review_file, backup_file, PKG/'SHA256SUMS.txt',
                       PKG/'data/visibility.json', PKG/'data/scene.json', PKG/'backup/reuse.json',
                       *[SOURCE/f for f in ['ship.json','bindings.json','import-manifest.json', 'FBX/batch_008.fbx','FBX/batch_009.fbx']],
                       ROOT/'Starship-Interior/src/meadow_station.gd']
    contract = {'schema': 'art-contract/1', 'task': 'MAIN533', 'owner': 'Codex', 'author': 'Claude',
                'goal': 'One continuous visible meadow wall-skin material segment without new geometry or silhouette changes.',
                'inputs': [ref(p) for p in contract_inputs],
                'previous': {'package': ref(PKG/'SHA256SUMS.txt'), 'status': 'source scope reviewed; native and GPU pending',
                             'instruction': 'Finish existing handoff if pending; preserve frozen package, no third FreightCore attempt or repeated renders.'},
                'main': {'parts': [pool[i] for i in IDS], 'scopeDecision': ref(proof_file),
                         'appearance': 'Preserve grey-green palette; broad coated-panel/sealant/roughness hierarchy. No fake doors/windows/equipment/text, micro-scratches or bright outlines.',
                         'allowed': ['UV0 UV/UVIndex and corresponding tangent/binormal arrays of exactly four nodes',
                                     'prefer reusing MAIN531 textures; at most one new <=1024 BC/ORM pair if needed',
                                     'at most one private MI; M_C03_Exterior + FlatNormal'],
                         'protected': ['vertices/topology/normals/otherUVs/slot names/order/pivots', 'assembly/collision/doors/lights/exposure',
                                       'shared MI and all other nodes including FreightCore candidate'],
                         'camera': {'reuse': 'meadow_95m_default from MAIN531', 'fullOcclusion': True,
                                    'ship': 'retain historical conservative box; explicitly not current C03',
                                    'candidateContext': 'FreightCore candidate may appear in both before/after; label combined candidate; only four skins differ'},
                         'deliver': ['editable source and only changed asset files', 'full batch node/array diff',
                                     'per-node private binding and rollback', 'one pair 720p CPU same-camera same-light images'],
                         'importNote': 'Batches contain other nodes: import only the four listed nodes to private paths. Do not overwrite whole batch or shared originals.'},
                'backup': {'scope': 'Read-only current three greenhouse shell/roof material and recovery-state mapping',
                           'seeds': ref(backup_file), 'generator': ref(ROOT/'Starship-Interior/src/meadow_station.gd'),
                           'deliver': 'One page + JSON: source/native paths, slots, current Unreal state driver or proven missing link. Reuse existing visibility data, no new render.',
                           'protected': 'No geometry/material/state changes; do not substitute uninstalled W02 modules.'},
                'source': (ART/'source-wall-skins-p1').relative_to(ROOT).as_posix(),
                'output': (ART/'candidate-wall-skins-p0').relative_to(ROOT).as_posix(),
                'budget': {'attempts': 2, 'comparisonPairs': 1, 'height': 720, 'cpuRenderThreads': 2,
                           'newTriangles': 0, 'newTexturesMax': 2, 'textureMaxDimension': 1024, 'privateMI': 1},
                'stop': ['No useful normal-distance improvement after two attempts', 'required change outside protected scope', 'source identity/transform disagreement'],
                'forbidden': ['Unreal/GPU execution', 'personal save access', 'Unity or frozen edits', 'long clips', 'production installation'],
                'authorFlags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
    contract_file = LAB/'Docs/ArtContracts/ART-WORLD-07-wall-skins-main533.json'
    save(contract_file, contract)
    block = '''## MAIN533 · 麦穗固定墙皮辨识与连续材质样段（Codex，2026-11-15）

用户请求Claude派工。发现MAIN531 candidate-current-surfaces-p0已生成，30文件、SHA256SUMS 0bd2271c…与12来源一致；独立FBX树比对仅FreightCore UV0/对应切线四数组变化。两张CPU图已直接看：左上受光小墙面板格可辨，但整帧收益有限，船体为保守盒、机位为历史K01；只完成源范围初审，未原生/GPU通过、未安装。两次尝试停止，不要求第三次精修、重渲或重包；若作者交接尚未完成，先完成原交接。

已查明四块大面板wpart_01475/01480/01481/01483来自station_blockout.wall_structure→station_wall.skin。独立按生成公式复算四角，最大偏差0.001006cm；当前运行绑定为meadow根下静态visual，不属于hangar leaves/warehouse。解除“可能为货门”的限制仅限这四件，记录Meadow533/wall-identity.json，不扩大到其它门或板。

已先在聊天给完整提示词：主项四墙皮连续材质样段，只改UV0/对应切线，优先复用MAIN531图集、最多新增1024 BC/ORM和1私有MI；几何、旧候选、共享材质、灯光/曝光保持。另目录source-wall-skins-p1/candidate-wall-skins-p0，最多两次、一组720CPU前后图、两线程。独立备用只读当前三组温室源件/槽/恢复状态调用链，24个种子件在greenhouse-seeds.json，无渲染、不改资源。契约ART-WORLD-07-wall-skins-main533.json，旧W02不当现装。

工程MAIN532已封普通诊断候选并取得一张量子外视，但额外depth采样有效性未通过，不能以此认定硬边原因或发布；失败证据保留，不重复同样运行。桌面仍MAIN529。本轮仅CPU初审/派工，无新游戏实拍、无运行资产变更；个人档未访问，Unity与冻结包保持。量子诊断继续由工程负责，不转交作者猜材质。
'''
    shared_checks = []
    for path in [LAB/'Docs/ArtRequests.md', ROOT/'Starship-Interior/docs/并行开发.md']:
        old = path.read_bytes()
        anchor = old.decode('utf-8-sig').splitlines()[0]
        shared.insert_before(path, anchor, block, identity='## MAIN533 · 麦穗固定墙皮辨识与连续材质样段')
        new = path.read_bytes()
        assert new.endswith(old) and new == shared.crlf(new)
        shared_checks.append({'path': str(path), 'oldSHA': hashlib.sha256(old).hexdigest(),
                              'newSHA': sha(path), 'previousBytesPreserved': True})
    checklist = LAB/'Docs/美术资源与优化清单.md'
    old = checklist.read_bytes()
    needle = 'MAIN530历史A不可见停止已验；MAIN531已纠正现装源，按RuntimeWorld当前麦穗外壳选择≤12件可见材质样段，先含机库/船遮挡；备用逐件绑定回退。W02及北辰复用件不作现装麦穗替换基线'.encode()
    replacement = 'MAIN531 FreightCore候选已做源范围初审，普通实拍待工程；两次制作停止。MAIN533已证明四块可见大面板是固定墙皮，派四件UV0/材质完整样段；备用当前三组温室恢复状态映射。W02不作现装替换基线'.encode()
    assert old.count(needle) == 1
    shared.atomic_write(checklist, old.replace(needle, replacement), expected=old)
    assert all(sha(PKG/name) == digest for name,digest in hashes.items())
    save(OUT/'dispatch-verification.json', {'task': 'MAIN533', 'passed': True,
        'packageUnchanged': True, 'contract': ref(contract_file), 'review': ref(review_file),
        'contractInputsExistAndMatch': all(sha(ROOT/x['path']) == x['sha256'] for x in contract['inputs']),
        'wallIdentity': ref(proof_file), 'sharedMarkdown': shared_checks,
        'gpuUsed': False, 'gameChanges': False, 'desktopVersion': 529,
        'personalSaveAccessed': False, 'frozenPackageWrites': False})
    print(json.dumps({'task':'MAIN533', 'passed':True, 'packageSHA':sha(PKG/'SHA256SUMS.txt'),
                      'contractSHA':sha(contract_file), 'maxWallErrorCm':max(x['maxCornerErrorCm'] for x in proof)},ensure_ascii=False))


if __name__ == '__main__':
    main()
