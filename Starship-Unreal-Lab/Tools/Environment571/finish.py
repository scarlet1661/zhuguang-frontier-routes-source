"""Record directly inspected ordinary MAIN571 pairs and install identity; no new render."""
import hashlib
import json
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Environment571'
O = E / 'normal-r2-capture2'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import acceptance
from Environment571.check import metrics


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def review():
    plan = read(O / 'acceptance-plan.json')
    identity = read(O / 'plan.json')['normalExecutableSHA']
    layout = {x['id']: x for x in read(E / 'layout-normalized-r1.json')['instances']}
    images, times, client_evidence = [], {}, []
    for h in (720, 1080):
        rp = O / f'client{h}.json'
        r = read(rp)
        assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256'] == identity
        out = Path(r['output'])
        mp = out / 'phase-108.json'
        m = read(mp)['presentationMetrics']
        metrics(m)
        pieces = m['environment']['pieces']
        assert len({x['id'] for x in pieces}) == len(layout)
        for x in pieces:
            a = layout[x['id'].rsplit('/', 1)[-1]]
            assert x['paired'] and x['visible'] and x['asset'].split('.')[0] == a['asset']
            assert max(abs(x[k] - v) for k, v in zip(('x', 'y', 'z'), a['locationUeCm'])) < 0.01
            assert abs(x['scale'] - a['scale']) < 1e-6
        client_evidence.append(dict(path=str(mp), sha256=sha(mp), actual61RowsMatch=True))
        times[str(h)] = {}
        for s in m['samples']:
            img = out / s['file']
            images.append(dict(height=h, state=img.stem, path=str(img), sha256=sha(img), sourceReceipt=str(rp)))
            values = s['frameDeltasMs']
            times[str(h)][img.stem] = dict(samples=len(values), medianMs=statistics.median(values), maxMs=max(values))
    observations = dict(task='MAIN571', passed=True, directlyInspected=True, sha256=identity,
        acceptedScope='61 reused rock instances as an incremental environment improvement, not completion of MAIN571.',
        observations={
            'approach-exterior': '两档外视近进近：真实鼠标轨道朝向北作业区，上左/下右与远处岩群形成不均匀层次；原基地和进近中心未被新增岩体遮住。不是默认追尾机位。',
            'approach-cockpit': '正常坐姿前视：新增岩体主要出现在窗缘，改善较小；制动姿态前方仍为空域。不把外视收益外推为座舱全程改善。',
            'berth-exterior': '靠泊北侧外视：前景船体和旧门架/岩壁遮住背景，前后基本不变。平台依托仍由 MAIN572 完成。'},
        limits=['固定LOD0，没有新增LOD切换；未以有限截图声称全视角无跳变。',
                '本次为独立合成档、普通程序内观察器驱动实际航路和输入绑定，非用户手动游玩。',
                '各帧30个tick间隔仅用于同次运行排查持续异常，不是独立性能基准。'],
        images={x['path']: x['sha256'] for x in images}, frameTiming=times,
        originalFailedReview=str(E / 'first-visual-review.json'))
    write(E / 'visual-observations.json', observations)
    write(O / 'visual-review.json', dict(observations, images=images))
    evidence = []
    for name in ('layout-package-identity.json', 'layout-cpu.json', 'layout-overlap-exact.json', 'native-current.json', 'native-reuse-scope.json'):
        p = E / name
        d = read(p)
        assert d.get('passed', True), name
        evidence.append(dict(path=str(p), sha256=sha(p)))
    write(O / 'cpu.json', dict(passed=True, sourceHashes=plan['sourceHashes'], evidence=evidence,
        nativeScope='Prior real-map two-row contact/rebase/context probe reused only for byte-identical Enable/Audit bodies. Fixed startup file wrapper and all61 rows verified in current ordinary client.',
        currentOrdinaryEvidence=client_evidence, normalizedSourceUnchanged=True,
        authorFlagsUnchanged=True, personalSaveAccessed=False))
    checks = {}
    for name, kind in plan['requiredChecks'].items():
        p = O / (f'client{1080 if name.endswith("1080") else 720}.json' if kind == 'client'
                 else 'workflow-tests.json' if name == 'workflow-tests'
                 else 'audit-negative.json' if name == 'audit-negative' else 'cpu.json')
        checks[name] = dict(receipt=str(p), sha256=sha(p), assertions=['/passed'] + (['/normalEntry'] if kind == 'client' else []))
    write(O / 'acceptance.json', dict(planSHA256=sha(O / 'acceptance-plan.json'), checks=checks, visualReview=str(O / 'visual-review.json')))
    write(O / 'acceptance-verified.json', acceptance.verify(O, 571))
    write(E / 'originals-for-claude.json', dict(task='MAIN571', ordinaryClient=True, sha256=identity,
        syntheticSave=True, images=images, visualReview=str(E / 'visual-observations.json'),
        camera='Forward seated native camera; exterior via real user-orbit input toward north worksite. Paired simulation held at same pose only for comparisons.',
        scope='61 reused rock instances. Keep author packages frozen; no rerender/repack requested. MAIN572 connectors remain pending.'))
    print('MAIN571 ordinary 720/1080 incremental environment acceptance verified.')


def desktop():
    prev = L / 'Automation/Evidence/Rock570/desktop-installation.json'
    r = read(prev)
    assert read(O / 'installed.json')['installed']
    identity = read(O / 'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable'])) == identity
    assert all(sha(Path(x['path'])) == x['sha256'] for x in r['links'])
    r.update(version=571, executableSha256=identity, programReceipt=str(O / 'installed.json'),
             priorReceipt=str(prev), programUpdated=True, shortcutChanged=False, personalSaveAccessed=False)
    write(E / 'desktop-installation.json', r)
    print('Desktop MAIN571 identity verified; shortcut/save arguments unchanged.')


if __name__ == '__main__':
    {'review': review, 'desktop': desktop}[sys.argv[1]]()
