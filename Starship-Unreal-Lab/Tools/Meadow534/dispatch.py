"""Record the completed MAIN533 source review and bounded MAIN534 art contract."""
from pathlib import Path
import hashlib
import json
import sys

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1'
PKG = ART / 'candidate-wall-skins-p0'
OUT = LAB / 'Automation/Evidence/Meadow534'
SOURCE = LAB / 'SourceData/RuntimeWorld'
PRIVATE = LAB / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.dont_write_bytecode = True
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
import shared_markdown as shared


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(path):
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)}


def save(path, data):
    if path.exists():
        raise RuntimeError('Already exists: ' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def main():
    assert not (OUT / 'dispatch-verification.json').exists(), 'Already dispatched'
    assert sha(PKG / 'SHA256SUMS.txt') == 'be3e6dbf9cf1727de3e76e2e07cc1360c2657a700eb806b4f05b23490549fea4'
    # The independent full-tree/source/reuse comparison was run in this turn.
    # Record its exact scope; do not rerender or repeat the earlier wall identity test.
    review = {
        'task': 'MAIN534 source review of MAIN533', 'package': ref(PKG / 'SHA256SUMS.txt'),
        'files': 25, 'hashEntriesVerified': 24, 'sourceReferencesVerified': 13,
        'independentFbxComparison': {
            'method': 'Recursive property-byte comparison of original and candidate FBX trees, using the previously reviewed k6 reader. Node names, child counts and sentinels also compared.',
            'batch_008.fbx': {'changedRecords': 12, 'nodes': ['wpart_01475', 'wpart_01480', 'wpart_01481']},
            'batch_009.fbx': {'changedRecords': 4, 'nodes': ['wpart_01483']},
            'allowedOnly': ['UVMap UV', 'UVMap UVIndex', 'corresponding Tangents', 'corresponding Binormals'],
            'originalVerticesUnchanged': True,
        },
        'reuseVerified': {'nativeRollbackMeshes': 4, 'referencedTextures': 2, 'newTextures': 0},
        'visual': 'Both CPU images directly viewed: the lit wall at upper left gains a continuous panel rhythm. Most of the frame is a conservative ship box; historical K01 camera is not current C03 evidence.',
        'images': [ref(p) for p in sorted((PKG / 'views').glob('*.png'))],
        'decision': 'Source scope accepted; proceed to isolated native/current-client comparison. No author repair or additional wall render requested.',
        'authorRepairRequired': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
        'backupFinding': 'Original Godot generator and current economy confirm shortage/restoring/recovered. World binding/advance and current presentation/art sources have no discovered phase-to-roof/label driver; runtime confirmation remains engineering work.',
        'editorialCorrection': 'README says only textures changed, but there are zero new texture files. Actual changes are UV0/tangents and one private material binding. Correct description here; do not reopen frozen package.',
    }
    review_file = LAB / 'Docs/ArtContracts/ART-WORLD-07-main533-source-review.json'
    save(review_file, review)
    manifest = read(SOURCE / 'import-manifest.json')
    label = next(x for x in manifest['labels'] if x['id'] == 'text_wpart_02322')
    old_label = next(x for x in read(SOURCE / 'ship.json')['labels'] if x['id'] == 'wpart_02322')
    roof_ids = [f'wpart_{i:05}' for i in range(2281, 2285)]
    roofs = [x for x in manifest['parts'] if x['id'] in roof_ids]
    assert len(roofs) == 4 and all(x['slots'] == ['wmat_0017'] for x in roofs)
    binding = next(x for x in read(SOURCE / 'bindings.json')['actors'] if x['actor'] == 'text_wpart_02322')
    font = SOURCE / 'NotoSansSC.ttf'
    state_rows = [
        {'phase': 'shortage', 'title': '三号温室', 'status': '等待泵件', 'asset': 'SM_W07_GreenhouseStatus_Shortage', 'roof': 'dim'},
        {'phase': 'restoring', 'title': '三号温室', 'status': '配件安装中', 'asset': 'SM_W07_GreenhouseStatus_Restoring', 'roof': 'dim'},
        {'phase': 'recovered', 'title': '三号温室', 'status': '生产已恢复', 'asset': 'SM_W07_GreenhouseStatus_Recovered', 'roof': 'lit'},
    ]
    inputs = [PKG / 'SHA256SUMS.txt', PKG / 'backup/greenhouse-map.json', review_file,
              SOURCE / 'ship.json', SOURCE / 'bindings.json', SOURCE / 'import-manifest.json',
              SOURCE / 'FBX/batch_021.fbx', SOURCE / 'FBX/batch_013.fbx', font,
              ROOT / 'Starship-Interior/src/meadow_station.gd', PRIVATE / 'WayfarerEconomy.cpp',
              PRIVATE / 'WayfarerWorld.cpp', LAB / 'Docs/文案评审/玩家界面文案必读.md']
    for stem in ['MI_wmat_0016', 'MI_wmat_0017', 'MI_label_wpart_02322']:
        inputs.append(LAB / 'Content/Wayfarer/Runtime/World/Materials' / (stem + '.uasset'))
    contract = {
        'schema': 'art-contract/1', 'task': 'MAIN534', 'author': 'Claude', 'owner': 'Codex',
        'goal': 'Make the existing third-greenhouse recovery states legible in the current world without changing gameplay or expanding the station.',
        'inputs': [ref(p) for p in inputs],
        'main': {
            'stateField': 'economy.frontier.phase', 'states': state_rows,
            'missingOrUnknown': {'labelVisible': False, 'roof': 'keep exported baseline; do not infer recovery'},
            'label': {'source': label, 'originalLayout': old_label, 'runtimeBinding': binding,
                      'font': ref(font), 'material': '/Game/Wayfarer/Runtime/World/Materials/MI_label_wpart_02322',
                      'rawMeshBoundsMetres': [[-1.3930002451, -0.0000002857, -0.324352026], [1.3930002451, 0.0000002857, 0.324352026]],
                      'convention': 'Reuse the source label FBX coordinate basis, node/pivot convention, front normal and original assembly transform. New private mesh must land at the same world plane. Provide explicit axis witnesses; no double unit conversion.',
                      'allowed': 'Three mutually exclusive two-line glyph meshes, no background plate; preserve established title/status hierarchy, colour and facing. Fit within existing world envelope, no larger than original maximum glyph height. At most 4824 triangles per displayed state.',
                      'assetRootProposal': '/Game/Wayfarer/Meadow534/GreenhouseStatus/',
                      'rollback': 'Restore original text_wpart_02322 mesh and original four roof materials.'},
            'roofs': roofs,
            'roofMaterials': {'dim': '/Game/Wayfarer/Runtime/World/Materials/MI_wmat_0017', 'lit': '/Game/Wayfarer/Runtime/World/Materials/MI_wmat_0016'},
            'visibilityFirst': 'Use a small deterministic CPU projection/ray check from existing reachable berth or regular cockpit positions. Keep actual station/shared-hangar/ship occlusion. If no useful view exists, stop mesh production and report evidence; do not relocate the sign, alter camera rules or open a passage.',
            'deliver': ['editable source and three label FBX only if visibility gate passes', 'state-to-asset/material bindings and source SHA', 'axis/front-face witnesses, bounds and per-state triangles', 'one three-state inspection board, clearly CPU and not native readability proof'],
            'engineering': 'Codex implements state observation and change-only visual switching, initial load/reload and native/GPU acceptance. Author supplies no gameplay simulation or production patch.',
        },
        'backup': {
            'task': 'One useful observation point within the existing meadow berth footprint',
            'deliver': 'Position/rotation/FOV, existing standing surface/source, blocking objects, projected 720p label height and whether the third roof can also be seen. Separate label and roof limits honestly; use existing geometry, no renders or route-wide sampling.',
            'independence': 'Can be completed from existing geometry even if glyph production is stopped.',
        },
        'source': (ART / 'source-greenhouse-state-p0').relative_to(ROOT).as_posix(),
        'output': (ART / 'candidate-greenhouse-state-p0').relative_to(ROOT).as_posix(),
        'budget': {'attempts': 2, 'cpuRenderThreads': 2, 'inspectionBoards': 1, 'newTextures': 0, 'newMaterials': 0, 'newCollision': 0},
        'protected': ['all frozen packages including MAIN531/533', 'station/ship silhouette and geometry except the replacement status glyphs', 'shared materials, lights, exposure, camera, paths and collisions', 'Unreal/Unity code and assets, personal saves'],
        'stop': ['no useful existing view', 'source coordinates disagree', 'changes outside the listed scope required', 'two attempts exhausted'],
        'authorFlags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
    }
    contract_file = LAB / 'Docs/ArtContracts/ART-WORLD-07-greenhouse-state-main534.json'
    save(contract_file, contract)
    block = '''## MAIN534 · 麦穗墙皮源验收与温室恢复表现派工（Codex，2026-11-15）

Claude MAIN533 candidate-wall-skins-p0 be3e6dbf已交齐：25文件/24哈希、13来源、4回退资产与2复用贴图匹配。独立FBX树比较batch008只12数组、batch009只4数组变化，均为四指定墙皮UV0及对应切线；几何保持。两张CPU图已直接审阅，左上受光墙段的板缝连续，保守船盒和历史机位限制仍在。接受源范围，无作者返修/重渲/重包；原生与当前C03普通实拍待工程，不称安装通过。回执ART-WORLD-07-main533-source-review.json。README“只改贴图”在此勘误为UV0/切线及私有绑定，不改冻结包。

备用缺口已对原生成器、RuntimeWorld及现行经济/世界源码核对：三号温室的shortage/restoring/recovered仍存在，但当前未找到屋面/烘焙状态牌的运行时驱动。MAIN534先在聊天给完整提示词，再落greenhouse-state-main534契约：只为原牌text_wpart_02322制作三态短字形，标题三号温室，状态等待泵件/配件安装中/生产已恢复；四条屋面2281–2284只复用既有亮暗材质。先查现有可达视角，不可见就停止，不搬牌或扩站；零新贴图/材质/碰撞。备用一处泊位观察机位与遮挡数据，无新渲染。工程负责真实状态接入与验收，不改经济、航路或存档。

本轮纯CPU审阅/派工，不重复已过墙皮生成、灯光或舱内检查，没有新游戏实拍，桌面仍MAIN529。MAIN532深度采样失败保留，量子诊断仍待工程修正采样坐标并作受控对照；不把调查当已修复。个人档未访问，Unity/冻结包未改，无常驻任务。
'''
    changes = []
    for path in [LAB / 'Docs/ArtRequests.md', ROOT / 'Starship-Interior/docs/并行开发.md']:
        old = path.read_bytes()
        anchor = old.decode('utf-8-sig').splitlines()[0]
        shared.insert_before(path, anchor, block, identity='## MAIN534 · 麦穗墙皮源验收与温室恢复表现派工')
        new = path.read_bytes()
        assert new.endswith(old) and new == shared.crlf(new)
        changes.append({'path': str(path), 'oldSHA': hashlib.sha256(old).hexdigest(), 'newSHA': sha(path), 'oldBytesPreserved': True})
    checklist = LAB / 'Docs/美术资源与优化清单.md'
    old = checklist.read_bytes()
    before = 'MAIN531 FreightCore候选已做源范围初审，普通实拍待工程；两次制作停止。MAIN533已证明四块可见大面板是固定墙皮，派四件UV0/材质完整样段；备用当前三组温室恢复状态映射。W02不作现装替换基线'.encode()
    after = 'MAIN531 FreightCore与MAIN533四墙皮候选均源范围初审通过，原生/普通实拍待工程，不重复制作。MAIN534派现装三号温室三态短状态牌与既有屋面亮暗绑定，先验证可达视角；备用单一泊位观察点。W02不作现装替换基线'.encode()
    assert old.count(before) == 1
    shared.atomic_write(checklist, old.replace(before, after), expected=old)
    save(OUT / 'dispatch-verification.json', {
        'task': 'MAIN534', 'passed': True, 'contract': ref(contract_file), 'sourceReview': ref(review_file),
        'contractInputsMatch': all(sha(ROOT / x['path']) == x['sha256'] for x in contract['inputs']),
        'sharedMarkdown': changes, 'gameChanged': False, 'gpuUsed': False,
        'desktopVersion': 529, 'personalSaveAccessed': False, 'frozenWrites': False,
    })
    print(json.dumps({'task': 'MAIN534', 'contractSHA': sha(contract_file), 'sourceReview': str(review_file), 'passed': True}, ensure_ascii=False))


if __name__ == '__main__':
    main()
