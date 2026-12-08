"""Accept inspected same-client originals, then use the ordinary program whitelist."""
import ctypes
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Interstellar492'
O = E / 'normal'
sys.path.insert(0, str(L / 'Tools'))
from Session370.capture import read, write, sha
from Workflow import acceptance
from Interstellar492.capture import SHOTS


def review():
    note = read(E / 'ordinary-visual-observations.json')
    identity = read(O / 'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['sha256'] == identity and note['directlyInspected']
    images = []
    for h in (720, 1080):
        receipt = O / f'journey{h}.json'
        r = read(receipt)
        assert r['passed'] and r['pid'] is None and r['sha256'] == identity and not r['testOnly']
        for names in SHOTS.values():
            for name in names:
                p = Path(r['output']) / (name + '.png')
                assert note['images'][str(p)] == sha(p)
                images.append(dict(height=h, state=name, path=str(p), sha256=sha(p), sourceReceipt=str(receipt)))
    assert len(images) == len(note['images']) == 16
    write(O / 'visual-review.json', dict(note, images=images))
    flags = {'normal-entry': '/normalEntry', 'transaction-recovery': '/transactionRecovery',
             'flight-handoff': '/flightHandoff', 'cross-process-freight': '/crossProcessFreight'}
    checks = {}
    for name, kind in read(O / 'acceptance-plan.json')['requiredChecks'].items():
        p = O / ('workflow-tests.json' if name == 'workflow-tests' else
                 'audit-negative.json' if name == 'audit-negative' else 'cpu.json')
        assertions = ['/passed']
        if kind == 'client':
            p = O / f'journey{1080 if name.endswith("1080") else 720}.json'
            if name in flags:
                assertions.append(flags[name])
        checks[name] = dict(receipt=str(p), sha256=sha(p), assertions=assertions)
    write(O / 'acceptance.json', dict(planSHA256=sha(O / 'acceptance-plan.json'), checks=checks,
                                     visualReview=str(O / 'visual-review.json')))
    write(O / 'acceptance-verified.json', acceptance.verify(O, 492))
    write(E / 'originals-for-claude.json', dict(task='MAIN492', ordinaryClient=True,
          sha256=identity, images=images, simulationAccelerated=True, manualHelmTest=False))


def install():
    from UI298 import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    prior = L / 'Automation/Evidence/Cabin483/normal/installed.json'
    assert read(prior)['installed']
    release.OUT = O
    release.DEST = L / 'Builds/Wayfarer-Playable-492'
    client = release.playable
    assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
    client.OUT, client.DEST, client.paths, client.OLD = O, release.DEST, release.paths, prior
    client.install(483, 492)
    p = L / 'Automation/Evidence/Cabin483/desktop-installation.json'
    r = read(p)
    assert sha(Path(r['executable'])) == read(O / 'plan.json')['normalExecutableSHA']
    for link in r['links']:
        assert sha(Path(link['path'])) == link['sha256']
    r.update(version=492, executableSha256=sha(Path(r['executable'])), programReceipt=str(O / 'installed.json'),
             priorReceipt=str(p), programUpdated=True, shortcutChanged=False, personalSaveAccessed=False)
    write(E / 'desktop-installation.json', r)


if __name__ == '__main__':
    {'review': review, 'install': install}[sys.argv[1]]()
