"""Mount the retriangulated natural rim beside the original mine query surface."""
import sys
from pathlib import Path

import numpy as np
from candidate_review import build, game, observe_stop_request
from crew_module_review import import_and_reopen
from candidate_space import sweep_poses, xyz
from continuous_mouth import mother, triangles
from site_checks import hits

out = game.lab/'Automation/Evidence/Rim621'
desktop = game.lab/'Automation/Evidence/Gantry618/desktop-installation.json'
assembly = game.lab/'Content/World428/Data/assembly.json'


def check_clearance():
    receipt = game.read(out/'admission.json')
    row, = [r for r in game.read(assembly)['pieces'] if r['id']=='belt_mine/foundation574/rock00']
    before = triangles(row, mother)*100
    after = triangles(row, Path(receipt['fbx']))*100
    assert game.digest(Path(receipt['fbx']))==receipt['fbxSHA'] and len(after)==14336
    changed = np.r_[np.any(after[:len(before)]!=before, axis=(1,2)),np.ones(len(after)-len(before),dtype=bool)]
    patch = after[changed]
    report = {}
    for ship,folder in [('红隼','Gantry618/terminal/shipping/720'),('雪鸮','RockStation614/snowowl/720')]:
        trace = out.parent/folder/'phase-108.json'
        voyage = game.read(trace)['presentationMetrics']
        track = voyage['track']
        hull = [xyz(voyage[k]) for k in ('hullMin','hullMax')]
        swept = sweep_poses(patch,track,hull,oriented=True)
        assert all(swept['segments'].values()) and not swept['conservativeBoxHits'], swept['conservativeBoxHits'][:1]
        count = 0
        for a,b in zip(track,track[1:]):
            if a['outbound']!=b['outbound'] or b['s']-a['s']>.12 or a['external']!=b['external']:
                continue
            origin,end = xyz(a['camera']),xyz(b['camera'])
            delta = end-origin
            length = np.linalg.norm(delta)
            if not 1e-5<length<10000:
                continue
            assert not (hits(patch,origin,delta/length)<=length).any(), (ship,a['s'])
            count += 1
        assert count>0
        report[ship] = dict(sourceSHA=game.digest(trace),shipSegments=swept['segments'],cameraSegments=count)
    game.write(out/'changed-clearance.json',dict(fbxSHA=receipt['fbxSHA'],changedPositionTriangles=len(patch),
        scope='Changed rim triangles versus recorded continuous ship and camera segments, in station cm.',
        hullIntersections=0,cameraIntersections=0,routes=report))


def prepare():
    game.guard.idle(game.host)
    receipt = game.read(out/'admission.json')
    assert game.digest(Path(receipt['fbx'])) == receipt['fbxSHA']
    assert game.digest(assembly) == game.read(desktop)['installedAssemblySHA']
    import_and_reopen(out)
    verified = game.read(out/'reopen.json')
    assert verified['counts'] == [12956,1380] and verified['simpleColliders'] == 0
    table = game.read(assembly)
    row, = [r for r in table['pieces'] if r['id']=='belt_mine/foundation574/rock00']
    assert row['asset'] == receipt['original'] and 'visualAsset' not in row
    row['visualAsset'] = verified['asset']
    if not (out/'bundle/files.json').exists():
        game.bundle(out, Path(verified['asset'][6:]), 'Rim623Cook', assembly=table)


if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1]=='prepare':
        prepare()
    elif sys.argv[1]=='clearance':
        check_clearance()
    elif sys.argv[1]=='build':
        build(out)
    else:
        height = int(sys.argv[1])
        native = game.read(out/'build/build.json')
        binary = out/'build'/game.exe.name
        assert native['hostRestored'] and game.digest(binary)==native['sha']
        game.capture('Cavern615', binary=binary, folder=out/'shipping'/str(height),
                     bundle_dir=out/'bundle', height=height, base_version=619)
        assert game.read(out/'shipping'/str(height)/'phase-108.json')['presentationMetrics']['rimAtBerth']
