"""Compare the engineering display in ordinary Shipping screenshots at the two service cameras."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image


LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / 'Automation/Evidence'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def unit(vector):
    return vector / np.linalg.norm(vector)


def inspect(folder, eye_offset, aim_offset):
    panel = next(row for row in read(LAB / 'SourceData/runtime-cabin-bindings.json')['texts']
                 if row['key'] == 'terminal_engineering')
    origin, normal, up = (np.array(panel[key]) for key in ('position', 'normal', 'up'))
    across = np.cross(up, normal)
    eye = origin + eye_offset
    forward = unit(origin + aim_offset - eye)
    right = unit(np.cross([0, 0, 1], forward))
    camera_up = np.cross(forward, right)
    result = {}
    program = read(folder / 'normal/plan.json')['normalExecutableSHA']
    for height in (720, 1080):
        receipt = read(folder / f'normal/patch{height}.json')
        assert receipt['passed'] and receipt['sha256'] == program
        for phase in ('station', 'bypass'):
            path = Path(receipt['output']) / f'patch-{phase}.png'
            with Image.open(path) as image:
                assert list(image.size) == receipt['resolution']
                width = image.width
                rgb = np.asarray(image.convert('RGB'), dtype=int)
            focal = width / (2 * math.tan(math.radians(32)))
            # Sample the face in widget space. A jamb can occlude the leftmost columns
            # while the other half still looks like a valid live screen.
            coverage = []
            for u in np.linspace(.06, .94, 9):
                visible = 0
                for v in np.linspace(.16, .92, 17):
                    ray = origin + across * (.5-u) * panel['width'] + up * (.5-v) * panel['height'] - eye
                    depth = ray @ forward
                    x = round(width / 2 + focal * (ray @ right) / depth)
                    y = round(height / 2 - focal * (ray @ camera_up) / depth)
                    assert depth > 0 and x > width * .29 and x < width and 0 <= y < height
                    r, g, b = rgb[y, x]
                    # The dark blue-green display substrate surrounds the lit glyphs.
                    visible += int(r < 30 and g-r > 5 and b-r > 10)
                coverage.append(round(visible / 17, 3))
            result[f'{height}-{phase}'] = dict(file=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                               columns=coverage, clear=min(coverage) >= .5)
    return dict(program=program, views=result)


if __name__ == '__main__':
    previous = inspect(EVIDENCE/'RobotStation327', (150, -145, 18), (36, -32, -32))
    current = inspect(EVIDENCE/'RobotStation328', (-68, -142, 3), (19, -17, -32))
    passed = all(not sample['clear'] for sample in previous['views'].values()) and all(sample['clear'] for sample in current['views'].values())
    (EVIDENCE/'RobotStation328/screen-visibility.json').write_text(
        json.dumps(dict(passed=passed, previous=previous, current=current), ensure_ascii=False, indent=2), encoding='utf8')
    raise SystemExit(0 if passed else 1)
