"""Reuse the two MAIN832 grey-model cameras with the accepted MAIN832 assembly as base."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = LAB / 'Automation/Evidence/K01Cowl833/review'
LAST = LAB / 'Tools/K01Nozzle832'


def render():
    spec = importlib.util.spec_from_file_location('nozzle_grey', LAST / 'grey.py')
    studio = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(studio)
    import render_geometry
    baseline = render_geometry.geometry

    def assembly832():
        rows, parts, pivots, hashes = baseline()
        sys.path.insert(0, str(HERE / 'model'))
        from measure import COWLS
        for name, fbx_path in COWLS.items():
            parts.update(render_geometry.fbx.batch_models(fbx_path, {name}))
        manifest = json.loads((LAST / 'model/manifest.json').read_bytes())
        for name, row in manifest['parts'].items():
            parts.update(render_geometry.fbx.batch_models(LAST / 'model' / row['fbx'], {name}))
            pivots[name] = row['pivot']
            hashes[name] = row['sha256']
        return rows, parts, pivots, hashes

    render_geometry.geometry = assembly832
    studio.HERE, studio.OUT = HERE, OUT
    studio.render()


if __name__ == '__main__':
    if '--plate' in sys.argv:
        sys.path.insert(0, str(HERE))
        from review import prior
        prior.OUT = OUT
        panels = []
        for key, angle in [('side', '登船侧'), ('rear', '尾斜')]:
            for state, title in [('assembly', '整组装配'), ('parts', '本次改面')]:
                panels.append((angle + '   ·   ' + title, prior.picture(OUT / f'clay-{key}-{state}.png')))
        prior.board('two-angle-clay.jpg', panels, 655, 456, 2)
    else:
        render()
