"""Check the A-cabinet service surfaces and sightlines against the installed P16 FBX."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from check_candidate import load_mesh
from verify_preparation import ray_hit


LAB = Path(__file__).resolve().parents[2]
P16 = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p16-coldchain-detail'
STOCK = P16 / 'fbx/SM_C03_Cooling_A.fbx'
STOCK_SHA = '2a6233a46116c226801c02402b8c65244a68292b5d9f2f548df72369081fda7f'


def triangles(path):
    faces = load_mesh(path)['faces']
    return np.array([[p[0], p[i], p[i + 1]]
                     for face in faces for p in [face['position']] for i in range(1, len(p) - 1)])


def samples():
    # Same service plane, screen footprint and robot contact disc as inspect_union.py.
    screen = [np.array([x, 277., z]) for x in np.linspace(-298.2, -244.2, 5)
              for z in np.linspace(106.5, 133.5, 3)]
    contact = [np.array([-351.2, 277., 93.45])]
    for angle in np.linspace(0., 2. * np.pi, 32, endpoint=False):
        contact.append(contact[0] + 10. * np.array([np.cos(angle), 0., np.sin(angle)]))
    return screen, contact


def compare(stock, candidate, views):
    screen, contact = samples()
    groups = {'serviceFace': [(p - [0., 1., 0.], p) for p in screen + contact]}
    for name, view in views.items():
        groups[name] = [(np.asarray(view['eye'], dtype=float), p) for p in screen]
    rows = {}
    for name, rays in groups.items():
        failures = []
        max_delta = 0.
        for origin, target in rays:
            direction = target - origin
            target_distance = np.linalg.norm(direction)
            direction /= target_distance
            _, old = ray_hit(stock, origin, direction)
            _, new = ray_hit(candidate, origin, direction)
            if not np.isfinite(old):
                raise ValueError(f'Baseline has no hit for {name} at {target}')
            if name == 'serviceFace' and abs(old - target_distance) > .01:
                raise ValueError(f'Baseline service plane changed at {target}')
            # A previously obstructed ray may open up; a newly obstructed one must be reviewed.
            if name == 'serviceFace':
                delta = abs(new - target_distance)
            else:
                delta = max(0., min(old, target_distance) - new)
            if not np.isfinite(new) or delta > .05:
                failures.append(target.tolist())
            if np.isfinite(delta):
                max_delta = max(max_delta, float(delta))
        rows[name] = dict(samples=len(rays), reviewPoints=failures, maxDeviationCm=max_delta)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fbx', type=Path)
    args = parser.parse_args()
    if hashlib.sha256(STOCK.read_bytes()).hexdigest() != STOCK_SHA:
        raise SystemExit('Installed P16 source identity needs review')
    views = json.loads((P16 / 'data/views.json').read_bytes())
    rows = compare(triangles(STOCK), triangles(args.fbx), views)
    print(json.dumps(dict(candidateSHA256=hashlib.sha256(args.fbx.read_bytes()).hexdigest(),
                          geometrySamplesOnly=True, groups=rows), indent=2))
    raise SystemExit(int(any(row['reviewPoints'] for row in rows.values())))
