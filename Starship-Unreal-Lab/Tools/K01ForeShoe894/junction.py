"""Check whether the new upper casing breaks the existing rub-rail surface."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForeShoe893.check import KEY, nearby, prior, tree
from K01ForeShoe894.model.build import BASE, OUT


def main():
    split = json.loads((OUT/'construction.json').read_bytes())['newFixedFrom']
    before, after = [prior.load(case, KEY)[0] for case in (BASE, HERE.name)]
    old, new = [np.asarray(m.faces) for m in (before, after)]
    assert np.array_equal(old[:split, :, :3], new[:split, :, :3])
    assert np.array_equal(old[:split, :, 6:], new[:split, :, 6:])
    assert before.slots[:split] == after.slots[:split]
    rail = tree(nearby(old[:split, :, :3]))
    casings = [tree(data[split:, :, :3]) for data in (old, new)]
    crossings = []
    old_occluded = 0
    offsets = []
    for z in range(-35, 21):
        for x in range(345, 586):
            origin = (x, 450, z)
            rim, a, b = [t.ray_cast(origin, (0, -1, 0), 225)[0] for t in (rail, *casings)]
            if a is not None and b is not None:
                offsets.append(b.y-a.y)
            if rim is not None and (a is None or rim.y >= a.y):
                old_occluded += 1
                if b is not None and b.y > rim.y:
                    crossings.append((x, z, b.y-rim.y))
    info = dict(unchangedHullPositionUvSlotTriangles=split, formerlyCoveredRays=old_occluded,
                newCasingThroughRail=crossings, pairedRays=len(offsets), maxOutwardDeltaCm=max(offsets),
                initialUniformDeltaTargetCm=.03, uniformDeltaWithinTarget=bool(max(offsets)<=.03),
                upperBandZCm=[-35,20])
    (OUT/'junction.json').write_text(json.dumps(info, indent=2))
    print(old_occluded, len(crossings), max(offsets))
    assert not crossings


if __name__ == '__main__':
    main()
