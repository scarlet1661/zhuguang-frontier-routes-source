"""Compare the two photographed upper casings with the same certified lower saddle."""
from pathlib import Path
import json

import numpy as np
from PIL import Image

from compare import pair
from casing import LAB, OUT, MESH
from review import OUT as SADDLE


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    import hashlib
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def region(rect, height):
    return tuple(round(v*height/720) for v in rect)


def installs(data):
    return [r for r in data['economy']['ledger'] if r.get('kind') == 'pump_install']


def compare_run(height, *, baseline=SADDLE, out=OUT, labels=None):
    old = baseline / str(height)
    new = out / str(height)
    captures = [read(directory / 'captures.json') for directory in (old, new)]
    release = read(OUT.parent / 'PumpCore738r3/normal/static.json')
    assert captures[0]['clientSha256'] == captures[1]['clientSha256'] == release['hashes']['WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe']
    seed_sha = digest(new / 'crew-seed.json')
    assert seed_sha == digest(old / 'crew-seed.json')
    receipt = read(new / 'phase-110.json')
    assert receipt['actualPackagedClient'] and receipt['passed'] and receipt['presentationMetrics']['normalEntry']
    assert all(not receipt[k] for k in ('nativeWindow', 'osInput', 'personalSaveAccessed'))
    assert all(row['pass'] for row in receipt['checks'])
    safety = read(new / 'client-safety.json')
    assert safety['exitCode'] == safety['windows'] == safety['endpoints'] == 0
    states = ['pump-ready.png', 'pump-withdraw.png', 'pump-insert.png', 'pump-locked.png']
    originals = {}
    labels = labels or ['原泵壳 · C2 低鞍座', 'C2 斜肩泵壳 · 同一低鞍座']
    for state in states:
        samples = [next(s for s in c['samples'] if s['file'] == state) for c in captures]
        assert samples[0] == samples[1], (height, state)
        paths = [old/state, new/state]
        hashes = [digest(path) for path in paths]
        assert hashes == [c['images'][state] for c in captures]
        originals[state] = {'before': str(paths[0].relative_to(LAB)), 'after': str(paths[1].relative_to(LAB)),
                            'sha256': hashes, 'cameraAndPose': samples[1]}
        if state not in ('pump-ready.png','pump-withdraw.png'):
            continue
        imgs = [Image.open(path).convert('RGB') for path in paths]
        assert all(im.size == (height*16//9,height) for im in imgs)
        before, after = (np.asarray(im,dtype=np.int16) for im in imgs)
        diff = np.abs(before-after).max(axis=2)
        def change(rect):
            x,y,x1,y1 = region(rect,height)
            area = diff[y:y1,x:x1]
            return {'boxPixels':[x,y,x1,y1],'pixelsOver16':int((area>16).sum()),
                    'pixelCount':int(area.size),'median':float(np.median(area))}
        casing = (515,293,854,423) if state=='pump-ready.png' else (495,346,1047,586)
        originals[state]['upperCasing'] = change(casing)
        originals[state]['background'] = change((55,225,257,349))
        assert originals[state]['upperCasing']['pixelsOver16'] > 0
        if state == 'pump-ready.png' and height == 720:
            pair(imgs,labels,out/'service-pair-720.png')
        if state == 'pump-withdraw.png' and height == 1080:
            pair(imgs,labels,out/'withdraw-pair-1080.png')
            crops = [im.crop(region((535,345,1062,595),height)) for im in imgs]
            pair(crops,labels,out/'pipe-root-1080.png')
    seed, final = [read(new / f) for f in ('crew-seed.json','repaired.json')]
    assert len(installs(final)) == len(installs(seed))+1
    assert installs(final) == installs(read(old / 'repaired.json'))
    assert final['voyage']['resolved'] and final['voyage']['event'] == 'pump'
    return {'resolution':[height*16//9,height], 'exeSha256':captures[1]['clientSha256'],
            'seedSha256':seed_sha,'sameCameraSameCorePose':True,'frames':originals,
            'addedPumpInstallEntries':1,'coolingRestored':True,
            'independentSave':True, 'windows':0,'osInput':False}


def main():
    upper = read(OUT/'reopen.json')
    assert upper == read(OUT/'import.json')
    source = read(OUT/'admission.json')
    assert upper['mesh']==MESH and upper['lodTriangles']==source['upperLOD']
    official = read(OUT/'host-restored.json')
    assert digest(LAB/official['relative']) == digest(LAB/'Automation/Work/Release382Assets'/official['relative']) == official['sha256']
    mounted = read(OUT/'combined/files.json')
    for folder in (OUT/'bundle', SADDLE/'bundle'):
        for name, sha in read(folder/'files.json').items():
            assert mounted[name] == digest(OUT/'combined'/name) == sha
    assert len(mounted)==6
    results = {'commit':source['commit'],'manifestSha256':source['manifestSha256'],
               'viewsComparedAgainst':'PumpMount739r1, original upper with the same C2 lower saddle',
               'native':upper, 'installedToDesktop':False, 'mountedBundles':mounted,
               'groupTrianglesWithC2Lower':source['groupWithC2Lower'],
               'previousMAIN590GroupBudget':source['previousMAIN590Budget'],
               'visualReview':{'outcome':'C2 shape and service clearance confirmed in isolated Shipping; local right neck transition recommended for revision.',
                               'repairView':'The clamp band, two ears and transverse bolt are visible at normal viewing distance; green shoulders now extend into both pipes.',
                               'withdrawView':'The upper shoulder terminates in a bright triangular point next to the right cast neck, followed by an abrupt dark vertical edge. See pipe-root-1080.png.',
                               'scope':'Cast junction of part_01700, right service view. Reuse saddle, clamp, socket, lights, gameplay and both cameras.',
                               'performance':'MAIN590 group totals were recomputed with both new parts. This acceptance did not measure frame time.'},
               'shots':{str(h):compare_run(h) for h in (720,1080)}}
    (OUT/'review.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n','utf8')


if __name__ == '__main__':
    main()
