"""Read-only review of the new UI session; no author builders or game processes."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
OUT = LAB / 'Automation/Evidence/Review375'
PACKAGE = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main373'
DIGEST = 'ce4b8472e320b84550dff905a0f40272db4f43d2d5a499b6ee50240f1f49adb2'
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import verify
from builds import write

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert len(verify(PACKAGE, DIGEST)) == 19
    refs = read(PACKAGE / 'data/r13.json')
    inputs = read(PACKAGE / 'inputs.json')
    data = read(PACKAGE / 'data/session-states.json')
    assert inputs['copyRules'] == sha(LAB / 'Docs/文案评审/玩家界面文案必读.md')
    for name in ('staging-main363', 'staging-main364', 'staging-main366'):
        verify(PACKAGE.with_name(name), refs[name]['sha256sums'])
    old = read(LAB / 'Automation/Evidence/Review374/resources.json')
    previous = {(str(Path(row['path']).resolve()), row['sha256']) for row in old['images']}
    index_path = ROOT / refs['session373']['originals']
    assert sha(index_path) == refs['session373']['sha256']
    index = read(index_path)
    assert index['actualShipping'] and index['testOnly']
    assert index['testClientSHA'] == refs['session373']['testClientSHA']
    native = {str(Path(row['path']).resolve()): row for row in index['images']}
    images, additions = [], []
    for name, supplied in refs['images'].items():
        path = (PACKAGE / supplied['ref']).resolve()
        assert sha(path) == supplied['sha256'], name
        identity = (str(path), supplied['sha256'])
        if supplied['package'] == 'Session373':
            actual = native[str(path)]
            assert actual['reviewed'] and actual['reusable']
            assert sha(Path(actual['phaseReport'])) == actual['phaseReportSha256']
            for key in ('phase', 'firstScreen', 'sha256'):
                assert supplied[key] == actual[key], (name, key)
            assert supplied['run'] == 'H'
            assert supplied['credits'] == actual['state']['credits']
            assert supplied['settled'] == (actual['state']['stage'] == 'settled')
            for key, value in supplied['cargo'].items():
                assert actual['cargo'][key] == value, (name, key)
            for key in ('alert', 'toast'):
                assert actual['ui'][key] == supplied[key], (name, key)
            assert supplied['commandMessage'] == actual['message']
            assert actual['state']['credits'] in (839, 2456)
            assert actual['state']['contract_terms']['instance'] == 'BR-001'
            additions.append(dict(name=name, path=str(path), credits=supplied['credits'],
                                  cargo=supplied['cargo'], firstScreen=supplied['firstScreen']))
        else:
            assert identity in previous, name
        images.append(dict(name=name, path=str(path), sha256=supplied['sha256']))
    assert len(images) == 138 and len(additions) == 20
    states = data['states']
    assert len(states) == 90
    assert states['t-crew-fail']['reopen'] == 't-crew-arrive'
    assert states['t-crew-fail']['on']['act:deliver'] == 't-crew-unload'
    assert states['r-settled-first']['img'] == 'mine-settled-reopen-first'
    inherited = []
    for correction in old['metadataCorrections']:
        supplied = refs['images'][correction['name']]
        mismatch = {k: v for k, v in correction['expected'].items() if supplied[k] != v}
        if mismatch:
            inherited.append(dict(name=correction['name'], file='data/r13.json', expected=mismatch,
                                  evidence=correction['evidence']))
    # Keep assertions intact, disable GPU, omit only duplicate screenshot writes.
    source = PACKAGE / 'source-main373/r13_shots.js'
    js = source.read_text('utf8')
    launch = 'executablePath: EDGE, headless: true'
    assert js.count(launch) == 1
    js = js.replace(launch, launch + ", args: ['--disable-gpu','--disable-gpu-compositing']")
    capture = "if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(capture) == 1
    js = js.replace(capture, '// Reuse immutable screenshots; behavioral assertions are unchanged.')
    (OUT / 'r13_shots_cpu.js').write_text(js, 'utf8')
    write(OUT / 'resources.json', dict(task='MAIN375', passed=True, package=str(PACKAGE),
        sha256sums=DIGEST, files=20, images=images, newNativeMappings=additions,
        uniqueImages=len({(i['path'], i['sha256']) for i in images}), states=len(states),
        authorWritingBuildersNotRerun=True, browserSource=str(source), browserSourceSHA=sha(source),
        nonblockingInheritedMetadata=inherited, newGameScreenshots=0,
        scope='Author-session resource/state acceptance; historical native images, no new GPU run.'))
    verify(PACKAGE, DIGEST)
    print(json.dumps(dict(passed=True, files=20, references=len(images), newMappings=len(additions),
                         states=len(states), inheritedMetadata=len(inherited))))

if __name__ == '__main__':
    main()
