"""Show the fitted joints in the two established studio views, assembled and isolated."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = LAB/'Automation/Evidence/K01Cowl834/review'
STUDIO = LAB/'Tools/K01Nozzle832'


def render():
    spec = importlib.util.spec_from_file_location('aft_studio', STUDIO/'grey.py')
    studio = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(studio)
    import render_geometry
    original = render_geometry.geometry

    def installed_assembly():
        rows, parts, pivots, hashes = original()
        for base in (STUDIO/'model', HERE.parent/'K01Cowl833/model'):
            for key, part in json.loads((base/'manifest.json').read_bytes())['parts'].items():
                parts.update(render_geometry.fbx.batch_models(base/part['fbx'], {key}))
                pivots[key] = part['pivot']
                hashes[key] = part['sha256']
        return rows, parts, pivots, hashes

    render_geometry.geometry = installed_assembly
    studio.HERE, studio.OUT = HERE, OUT
    studio.render()


if __name__ == '__main__':
    if '--plate' in sys.argv:
        sys.path.insert(0, str(LAB/'Tools'))
        from K01Nozzle832 import review
        review.OUT = OUT
        tiles = [(f'{angle}   ·   {caption}', review.picture(OUT/f'clay-{camera}-{state}.png'))
                 for camera, angle in [('side','登船侧'), ('rear','尾斜')]
                 for state, caption in [('assembly','装配'), ('parts','本次改面与连接件')]]
        review.board('joint-clay.jpg', tiles, 660, 459, 2)
    else:
        render()
