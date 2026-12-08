"""Tie the captured player views to the reviewed mesh and isolated launcher."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    here = Path(__file__).resolve().parent
    evidence = here.parents[1] / 'Automation/Evidence'
    case = evidence / 'K01Windshield831'
    comparisons = read(case / 'review/camera-comparison.json')
    geometry = read(here / 'model/manifest.json')
    original = evidence / 'K01HullShellStudy/whole-assembly-study/no-exposed-hinges/boarding-side-clean.png'
    native = Path(read(case / 'shipping/after/1080/inputs.json')['source'])
    assert native.is_relative_to(case / 'assets')
    name = 'SM_K01_ForwardShell829'
    mesh = read(native / 'reopen.json')[name]
    recipe = read(native / 'recipe.json')
    assert digest(here / 'model' / geometry['fbx']) == geometry['sha256'] == recipe['model']['sha256']
    assert geometry['triangles'] == mesh['triangles'] and mesh['simpleCollision'] == 0
    playable = read(case / 'playable.json')
    assert Path(playable['launcher']).is_file() and not playable['installedOnDesktop']
    panes = read(here / 'model/sightlines.json')['panes']
    assert all(p['newlyObstructed'] == 0 for p in panes.values())
    pilot = {}
    for h in (720, 1080):
        folder = case / 'shipping/after' / str(h)
        packaged = read(folder / 'phase-110.json')
        assert packaged['actualPackagedClient'] and not packaged['personalSaveAccessed']
        shots = read(folder / 'captures.json')
        assert shots['clientSha256'] == playable['binarySha256']
        assert all(s['meshParts']['forward']['triangles'] == mesh['triangles'] for s in shots['samples'])
        eye = comparisons[f'{h}/pilot-eye.png']
        images = []
        for variant in ('before','after'):
            with Image.open(eye[variant]) as im:
                # Image coordinates of the forward glass and pillars, above the main display
                # and below the transient notification banner.
                w, height = im.size
                images.append(np.asarray(im.convert('RGB').crop((0,round(.16*height),w,round(.60*height))),dtype=np.int16))
        diff = np.abs(images[0]-images[1]).max(axis=2)
        pilot[str(h)] = dict(pixels=int(diff.size), changedOver12=int((diff>12).sum()))
    assert len(comparisons) == 6
    report = dict(reference=str(original), referenceSHA256=digest(original), modelSHA256=geometry['sha256'],
                  unchangedTriangles=geometry['protectedUnchangedTriangles'], native=mesh,
                  unobstructedBaselineRays=sum(p['baselineOpen'] for p in panes.values()),
                  newlyObstructedRays=0, pilotViewComparison=pilot, views=comparisons, launcher=playable['launcher'],
                  installedOnDesktop=False, personalSaveAccessed=False)
    (case / 'review/acceptance.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(pilot))


if __name__ == '__main__':
    main()
