"""Revise the stationary taper and the moving fore-foot saddle, in ship cm."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01ForeShoe893.model.build import FOOT, KEY, face, io, join, prior, section

BASE = 'K01ForeShoe893'
OUT = TOOLS.parent / 'Automation/Evidence' / HERE.parent.name


def fairing(mesh):
    # The outboard ridge follows the sloping rail down to the metal throat.
    # Its bevels are part of the casing, so their width decreases with the load face.
    stations = [
        (20, 350, 585, 296, 343, 35, 19),
        (7, 354, 581, 290, 342, 34, 19),
        (-35, 375, 560, 264, 313, 30, 17),
        (-77, 389, 526, 244, 293, 25, 15),
        (-119, 402, 490, 230, 264, 15, 9),
        (-127, 406, 483, 225, 254, 12, 7),
        (-131, 409, 479, 222, 247, 10, 6),
    ]
    rings = []
    for spec in stations:
        q = section(*spec)
        # Give each turn of the front face its own narrow catchlight.
        front = []
        for i, pt in enumerate(q):
            if i in (4, 5):
                for near in (q[i - 1], q[i + 1]):
                    front.append(pt + (near - pt) * min(.17, 3 / np.linalg.norm(near - pt)))
            else:
                front.append(pt)
        rings.append(np.array(front))
    for a, b in zip(rings, rings[1:]):
        join(mesh, a, b, [3, 3, 3, 5, 6, 6, 6, 5, 3, 3])
    face(mesh, rings[0], 3, [0, 0, 1])
    lip = rings[-1]
    center = lip.mean(axis=0)
    inner = center + (lip-center)*[.93, .79, 1] + [0, 0, 1.4]
    ceiling = inner + [0, 0, 12]
    for i in range(len(lip)):
        j = (i + 1) % len(lip)
        face(mesh, [lip[i], lip[j], inner[j], inner[i]], 6, [0, 0, -1])
        q = np.array([inner[i], inner[j], ceiling[j], ceiling[i]])
        face(mesh, q, 3, center-q.mean(axis=0))
    face(mesh, ceiling, 3, [0, 0, -1])


def foot_cap(mesh, bottom, top):
    # A rolled steel soleplate with a broad upper bevel and an inset saddle.
    specs = [
        (bottom, 396.3, 493.7, 144.3, 215.7, 8, 6),
        (bottom+1.6, 394.4, 495.6, 142.4, 217.6, 8.5, 6.5),
        (bottom+5.7, 394.4, 495.6, 142.4, 217.6, 8.5, 6.5),
        (bottom+8.2, 396.2, 493.8, 144, 216, 8.5, 6.5),
        (bottom+10.6, 400.5, 489.5, 148.5, 211.5, 8.1, 6.3),
        (top, 403.5, 486.5, 151.5, 208.5, 8, 6),
    ]
    rings = [section(*s) for s in specs]
    for a, b in zip(rings, rings[1:]):
        join(mesh, a, b, [1]*8)
    face(mesh, rings[0], 0, [0, 0, -1])
    face(mesh, rings[-1], 1, [0, 0, 1])


def saddle(mesh, z):
    # Bolster at the toe, narrower neck, broad return under the fixed taper.
    specs = [
        (z-.5, 404, 456, 188, 208, 8, 4),
        (z+1.9, 404, 456, 188, 208, 8, 4),
        (z+5.1, 408, 452, 188, 205.7, 7, 4),
        (z+9, 408.5, 451.5, 188, 206.2, 7, 4.4),
        (-110, 397.5, 456, 187, 215, 9, 6),
        (-103, 396, 457, 187, 216, 9, 6),
    ]
    rings = [section(*s) for s in specs]
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        join(mesh, a, b, ([1]*8 if i < 2 else [0, 0, 0, 1, 1, 1, 0, 0]))
    face(mesh, rings[0], 0, [0, 0, -1])
    face(mesh, rings[-1], 0, [0, 0, 1])


def main():
    old = json.loads((OUT.parent / BASE / 'construction.json').read_bytes())
    casing, hull_row, hull_uv = prior.load(BASE, KEY)
    count = old['newFixedFrom']
    assert len(casing.faces) - count == 124
    casing.faces = casing.faces[:count]
    casing.slots = casing.slots[:count]
    fairing(casing)
    shoe, foot_row, foot_uv = prior.load(BASE, FOOT)
    foot = io.Surface()
    z = np.asarray(shoe.faces)[:, :, 2]
    foot_cap(foot, z.min(), old['footTopCm'])
    cap_faces = len(foot.faces)
    saddle(foot, old['footTopCm'])
    parts = {}
    for key, mesh, row, uv in [(KEY, casing, hull_row, hull_uv), (FOOT, foot, foot_row, foot_uv)]:
        io.HERE = HERE
        io.ORIGINS[key] = np.asarray(row['pivotCm'])
        io.ASSET = row['asset'].split('/Meshes/')[0]
        parts[key] = io.register(key, mesh, row['slotAssets'], uv, row['sha256'], dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts), indent=2))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(newFixedFrom=count, newCheekFrom=cap_faces,
        footTopCm=old['footTopCm'], footBottomCm=float(z.min()), fixedLipZCm=-131,
        fixedLipBeforeZCm=-112, fixedLipToSeatPlaneCm=round(-131-old['footTopCm'],3)), indent=2))


if __name__ == '__main__':
    main()
