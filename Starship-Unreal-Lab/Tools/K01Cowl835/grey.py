"""Inspect the re-formed engine shoulders in the existing two-angle studio."""
import hashlib
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
OUT = TOOLS.parent / 'Automation/Evidence/K01Cowl835/review'
STUDIO = TOOLS / 'K01Nozzle832'


def main():
    recipe = importlib.util.spec_from_file_location('nozzle_studio', STUDIO / 'grey.py')
    studio = importlib.util.module_from_spec(recipe)
    recipe.loader.exec_module(studio)
    import render_geometry

    upstream = render_geometry.geometry

    def baseline():
        rows, parts, pivots, hashes = upstream()
        for folder in (STUDIO, TOOLS / 'K01Cowl833', TOOLS / 'K01Cowl834'):
            model = folder / 'model'
            manifest = json.loads((model / 'manifest.json').read_bytes())
            for key, part in manifest['parts'].items():
                path = model / part['fbx']
                assert hashlib.sha256(path.read_bytes()).hexdigest() == part['sha256']
                parts.update(render_geometry.fbx.batch_models(path, {key}))
                pivots[key] = part['pivot']
                hashes[key] = part['sha256']
        return rows, parts, pivots, hashes

    render_geometry.geometry = baseline
    studio.HERE, studio.OUT = HERE, OUT
    studio.render()


if __name__ == '__main__':
    main()
