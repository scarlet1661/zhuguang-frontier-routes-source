"""Replace just the four equipment batches at the start of each MAIN837 shoulder."""
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE))
from K01Shoulder836.model.build import Form, s

BASE = TOOLS / 'K01Shoulder837/model'


def corner_errors(reference, actual):
    """Match winding by position before comparing FBX corner attributes."""
    a, b = np.asarray(reference), np.asarray(actual)
    assert a.shape == b.shape
    order = np.linalg.norm(a[:, :, None, :3] - b[:, None, :, :3], axis=-1).argmin(axis=2)
    assert np.all(np.sort(order, axis=1) == np.arange(3))
    b = np.take_along_axis(b, order[:, :, None], axis=1)
    return dict(positionCm=float(np.abs(a[:, :, :3]-b[:, :, :3]).max()),
                uv=float(np.abs(a[:, :, 6:]-b[:, :, 6:]).max()),
                normal=float(np.linalg.norm(a[:, :, 3:6]-b[:, :, 3:6], axis=2).max()))


def main():
    from pump import build_pump
    from vanes import build_vanes

    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec = importlib.util.spec_from_file_location('nozzle_io', TOOLS/'K01Nozzle832/model/build.py')
    io = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(io)
    io.HERE, io.ASSET = HERE, '/Game/K01ShellMatch830'
    rows = json.loads((BASE/'manifest.json').read_bytes())['parts']
    parts, checks = {}, {}
    for key, sign in [('part_02487', -1), ('part_02488', 1)]:
        row = rows[key]
        source = BASE/row['fbx']
        assert s.digest(source) == row['sha256']
        raw = s.source.batch_models(source, {key})[key]
        pivot = np.asarray(row['pivot'])
        mesh = s.read_surface(raw, 100, pivot)

        # MAIN836 put these four named batches first. MAIN837 retained them.
        old = Form(sign, raw['slots'])
        old.vanes()
        old.pump()
        removed = len(old.sheet.faces)
        error = corner_errors(old.sheet.faces, mesh.faces[:removed])
        assert error['positionCm'] < .002 and old.sheet.slots == mesh.slots[:removed], (key, error)

        new = Form(sign, raw['slots'])
        build_vanes(new)
        vane_count = len(new.sheet.faces)
        build_pump(new)
        count = len(new.sheet.faces)
        pump_tree = s.donor_bvh(new.sheet.faces[vane_count:])
        vane_tree = s.donor_bvh(new.sheet.faces[:vane_count])
        intersections = pump_tree.overlap(vane_tree)
        assert not intersections, (key, 'coolant assembly intersects air cassette', intersections[:6])

        new.sheet.faces.extend(mesh.faces[removed:])
        new.sheet.slots.extend(mesh.slots[removed:])
        out = io.register(key, new.sheet, row['slotAssets'], list(raw['UV']), row['sha256'],
                          dict(equipmentTriangles=count, featureTriangles=dict(new.features)))
        assert np.allclose(out['boundsLocalCm'], row['boundsLocalCm'], atol=.002)
        reread = s.source.batch_models(HERE/out['fbx'], {key})[key]
        exported = s.read_surface(reread, 100, pivot)
        retained = corner_errors(mesh.faces[removed:], exported.faces[count:])
        assert exported.slots[count:] == mesh.slots[removed:]
        assert retained['positionCm'] < .002 and retained['uv'] < .00001, (key, retained)
        checks[key] = dict(retainedTriangles=len(mesh.faces)-removed, oldEquipmentTriangles=removed,
                           newEquipmentTriangles=count, vaneTriangles=vane_count, pumpTriangles=count-vane_count,
                           retainedCornerErrors=retained, pumpToVaneSurfaceCrossings=len(intersections))
        parts[key] = out
    for filename, content in [('geometry.json', checks), ('manifest.json', dict(base='MAIN837', parts=parts))]:
        (HERE/filename).write_text(json.dumps(content, indent=2)+'\n', encoding='utf-8')
    print(checks, flush=True)


if __name__ == '__main__':
    main()
