"""Accept directly inspected MAIN567 ordinary originals, then verify desktop identity."""
import hashlib
import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Relay567'
O = E / 'normal-r1'
sys.dont_write_bytecode = True
sys.path.insert(0, str(L / 'Tools'))
from Workflow import acceptance


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, v):
    p.write_bytes((json.dumps(v, ensure_ascii=False, indent=2) + '\n').encode())


def review():
    note = read(E / 'visual-observations.json')
    identity = read(O / 'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256'] == identity
    images = []
    for h in (720, 1080):
        rp = O / f'client{h}.json'
        r = read(rp)
        assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256'] == identity
        out = Path(r['output'])
        p = read(out / 'phase-108.json')['presentationMetrics']
        assert p['meshesRestored'] and p['comparisonOnly'] and p['changedParts'] == 8
        assert len(p['samples']) == 6
        for s in p['samples']:
            img = out / s['file']
            assert note['images'][str(img)] == sha(img)
            images.append(dict(height=h, state=img.stem, path=str(img),
                               sha256=sha(img), sourceReceipt=str(rp)))
    write(O / 'visual-review.json', dict(note, images=images))
    checks = {}
    for name, kind in read(O / 'acceptance-plan.json')['requiredChecks'].items():
        p = O / (f'client{1080 if name.endswith("1080") else 720}.json' if kind == 'client'
                 else 'workflow-tests.json' if name == 'workflow-tests'
                 else 'audit-negative.json' if name == 'audit-negative' else 'cpu.json')
        checks[name] = dict(receipt=str(p), sha256=sha(p),
                            assertions=['/passed'] + (['/normalEntry'] if kind == 'client' else []))
    write(O / 'acceptance.json', dict(planSHA256=sha(O / 'acceptance-plan.json'),
                                     checks=checks, visualReview=str(O / 'visual-review.json')))
    write(O / 'acceptance-verified.json', acceptance.verify(O, 567))
    write(E / 'originals-for-claude.json', dict(task='MAIN567', ordinaryClient=True,
          sha256=identity, images=images, syntheticSave=True,
          scope='8 relay visual states, seven original colliders; existing Online transition; three fixed paired views. Original contacts, lighting, exposure settings and save state preserved.'))
    print('MAIN567 ordinary paired views accepted at 720p and 1080p.')


def desktop():
    prev = L / 'Automation/Evidence/Mine566/desktop-installation.json'
    r = read(prev)
    assert read(O / 'installed.json')['installed']
    identity = read(O / 'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable'])) == identity
    assert all(sha(Path(x['path'])) == x['sha256'] for x in r['links'])
    r.update(version=567, executableSha256=identity, programReceipt=str(O / 'installed.json'),
             priorReceipt=str(prev), programUpdated=True, shortcutChanged=False, personalSaveAccessed=False)
    write(E / 'desktop-installation.json', r)
    print('Desktop MAIN567 verified; shortcut and original save arguments unchanged.')


if __name__ == '__main__':
    {'review': review, 'desktop': desktop}[sys.argv[1]]()
