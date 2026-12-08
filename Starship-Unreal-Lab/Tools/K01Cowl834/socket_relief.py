"""Fit the aft closing edge of each socket behind the pressed white canopy."""
import hashlib
import importlib.util
import json
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'K01Cowl833/model'
DEST = HERE / 'model'
spec = importlib.util.spec_from_file_location('cowl833_build', SRC / 'build.py')
cowl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cowl)
mesh_io = cowl.previous


def clip_closing_edge(key, row):
    donor = SRC / row['fbx']
    assert hashlib.sha256(donor.read_bytes()).hexdigest() == row['sha256']
    original = mesh_io.source.batch_models(donor)[key]
    pivot = mesh_io.ORIGINS[key]
    mesh = mesh_io.read_surface(original, 100., pivot)
    assert len(mesh.faces) == row['triangles']
    changed = []
    witness = None
    for i in range(row['sourceTriangles'], len(mesh.faces)):
        corners = mesh.faces[i]
        points = corners[:, :3]
        aft = (abs(points[:, 0] + 1144.01) < .04) & (abs(points[:, 2] - 235.67) < .04)
        crest = (abs(points[:, 0] + 1125.11) < .04) & (abs(points[:, 2] - 269.06) < .04)
        jamb = original['slots'][mesh.slots[i]] == 'K01_SageFrame'
        tuck = np.clip((points[:, 2]-177.) / 70., 0., 1.) if jamb else np.zeros(3)
        if not (aft | crest).any() and not tuck.any():
            continue
        changed.append(i)
        old_normal = np.cross(points[1]-points[0], points[2]-points[0])
        old_corners = corners[:, 3:6].copy()
        # The inboard end of the return must tuck behind the roof edge even
        # from aft. The outboard crest projects through the sloping roof skin.
        a = (np.abs(points[aft, 1]) - 575.) / 35.
        b = (np.abs(points[crest, 1]) - 569.) / 35.
        points[aft, 0] += 13. - 6. * a
        points[crest, 0] += 5. - 3. * b
        points[crest, 2] -= 10. * b
        # The upright's top was emerging through the shoulder lid as a pale
        # triangular island. Ease its last four stations under that existing skin.
        points[:, 0] += 10. * tuck
        points[:, 1] -= np.sign(points[:, 1]) * 24. * tuck
        if np.any(crest & (abs(points[:, 1]) > 600.)):
            witness = points[crest & (abs(points[:, 1]) > 600.)][0] - pivot
        normal = np.cross(points[1]-points[0], points[2]-points[0])
        assert np.dot(normal, old_normal) > 0., (key, i)
        normal /= np.linalg.norm(normal)
        # These pressed flats have one authored outward normal per triangle.
        assert np.min(old_corners @ old_corners[0]) > .999, (key, i)
        corners[:, 3:6] = normal if np.dot(normal, old_corners[0]) >= 0 else -normal
    assert changed and witness is not None
    for i in (1670, 1671):
        assert i in changed and original['slots'][mesh.slots[i]] == 'K01_LipShade'
        mesh.slots[i] = original['slots'].index('K01_CastSlate')
    mesh_io.HERE = DEST
    mesh_io.ASSET = '/Game/K01Cowl834'
    result = mesh_io.register(key, mesh, row['slotAssets'], list(original['UV']), row['sha256'],
                              dict(sourceTriangles=row['sourceTriangles'], features=row['features'],
                                   relievedTriangles=changed))
    assert result['triangles'] == row['triangles']
    result['orientationWitnessesLocalCm'].append(witness.round(5).tolist())
    return result


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base = json.loads((SRC/'manifest.json').read_bytes())['parts']
    DEST.mkdir(parents=True, exist_ok=True)
    output = {key: clip_closing_edge(key, base[key]) for key in ('part_02478', 'part_02479')}
    (DEST/'socket-rows.json').write_text(json.dumps(dict(parts=output), indent=2), encoding='utf-8')
    for key, row in output.items():
        print(key, row['sha256'], row['relievedTriangles'])
