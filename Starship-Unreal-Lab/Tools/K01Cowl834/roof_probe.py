"""Identify front and underlying geometry along real camera rays near the pressed lid."""
import json
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OLDER = HERE.parent / 'K01Cowl833/model'
sys.path.insert(0, str(OLDER))
import measure


def assembly(folders, shell_only=False):
    rows, parts = measure.scene()
    for manifest in folders:
        for key, row in json.loads(manifest.read_bytes())['parts'].items():
            parts[key] = measure.prior.fbx.batch_models(manifest.parent / row['fbx'])[key]
    if shell_only:
        parts = {'part_02484': parts['part_02484']}
    return measure.tree(rows, parts)


def trace(scene, camera, x, y):
    tree, labels = scene
    direction = Vector(camera.ray(x + .5, y + .5)).normalized()
    origin = Vector(camera.eye)
    hits = []
    for _ in range(5):
        loc, n, idx, _ = tree.ray_cast(origin, direction)
        if idx is None:
            break
        hits.append(dict(part=labels[idx][0], slot=labels[idx][1], tri=labels[idx][2],
                         point=[round(f, 2) for f in loc], dot=round(n.dot(direction), 4)))
        origin = loc + direction * .025
    return hits


def main():
    after = '--after' in sys.argv
    relief = '--relief' in sys.argv
    folders = [OLDER/'manifest.json']
    if after or relief:
        folders.append(HERE/'model'/('socket-rows.json' if relief else 'manifest.json'))
    scene = assembly(folders)
    roof = assembly(folders, shell_only=True)
    camera = measure.Camera('stern')
    coords = [(873, 625), (872, 625), (874, 624), (871, 626), (871, 623), (872, 630),
              (868, 625), (879, 626), (863, 640), (858, 641), (855, 642)]
    data = {f'{x},{y}': trace(scene, camera, x, y) for x, y in coords}
    def nearest(geom, origin, direction):
        idx = geom[0].ray_cast(origin, direction)[2]
        return geom[1][idx][:2] if idx is not None else (None, None)
    coverage = {}
    for label, sign in [('starboard', 1), ('port_mirrored_camera', -1)]:
        mirror = np.array([1, sign, 1])
        eye = Vector(camera.eye * mirror)
        painted, penetrations = 0, []
        for y in range(613, 637):
            for x in range(860, 884):
                for dx, dy in ((.25,.25),(.75,.25),(.25,.75),(.75,.75)):
                    direction = Vector(camera.ray(x+dx, y+dy) * mirror)
                    if nearest(roof, eye, direction) != ('part_02484', 'K01_Ivory'):
                        continue
                    painted += 1
                    key, slot = nearest(scene, eye, direction)
                    if key in ('part_02478', 'part_02479'):
                        penetrations.append((x+dx,y+dy))
        coverage[label] = dict(paintedSamples=painted, socketInFront=len(penetrations))
    print('COVERAGE', coverage)
    data['outerPaintCoverage'] = coverage
    measure.prior.VIEWS['grazing'] = ((-1430.,1260.,37.),4.624604,-56.840434,55.,(0,0,1920,1080))
    close = measure.Camera('grazing')
    landmarks = {'existingFold':[(819,229),(903,216),(927,265),(914,285),(960,281)],
                 'exteriorShoulder':[(1096,194)],'receiverAtBeam':[(1054,802)],'uprightToFoot':[(1039,715)]}
    data['grazingJoints'] = {
        name:[dict(x=x,y=y,first=trace(scene, close, x, y)[0]) for x,y in points]
        for name, points in landmarks.items()
    }
    out = HERE.parents[1]/'Automation/Evidence/K01Cowl834/review'
    out.mkdir(parents=True, exist_ok=True)
    state = 'after' if after else 'socket-only' if relief else 'before'
    (out / f'roof-rays-{state}.json').write_text(
        json.dumps(data, indent=2), encoding='utf-8')
    if after or relief:
        assert all(v['paintedSamples'] > 0 and v['socketInFront'] == 0 for v in coverage.values())


if __name__ == '__main__':
    main()
