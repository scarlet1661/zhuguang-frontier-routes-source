"""Compare the selected painting and both client captures in the original C framing."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from K01Nozzle832 import review as photo

CASE = photo.EVIDENCE / 'K01RoofTurret842R1'
BEFORE = photo.EVIDENCE / 'K01RoofTurret842/shipping/285c2fb26dc0/1080'
CONCEPT = photo.EVIDENCE / 'K01RoofTurret841Scope/design-options/concept-C.png'
ROOF = (70, 260, 720, 740)


def opening_at_foot(image):
    """Width of the visible strip of light deck between cheeks just above the foot."""
    luma = np.asarray(image.convert('L'))
    rows = []
    for y in (267, 268, 269):
        dark = luma[y] < 122
        # At this camera x=242 lies inside the fixed broad cheek in each image.
        if not dark[242]:
            continue
        left_edges = np.flatnonzero(~dark[243:365])
        if not len(left_edges):
            continue
        first_light = int(left_edges[0]) + 243
        dark_ranges = np.flatnonzero(np.diff(np.r_[False, dark[first_light:385], False]))
        for start, end in dark_ranges.reshape(-1, 2):
            if end - start > 3:
                rows.append(dict(y=y, nearEdge=first_light-1, farEdge=first_light+int(start),
                                 openPixels=int(start)))
                break
    return rows


def review(folder):
    photo.OUT = CASE / 'review'
    photo.OUT.mkdir(exist_ok=True, parents=True)
    reference = photo.picture(CONCEPT).resize((650, 480), Image.Resampling.LANCZOS)
    previous, prev_camera, prev_source = photo.shipping(BEFORE, 'roof-service.png')
    current, new_camera, source = photo.shipping(folder, 'roof-service.png')
    assert prev_camera == new_camera and previous.size == current.size == (1920, 1080)
    pics = [('选定 C 版  ·  概念', reference),
            ('调整前  ·  实拍', previous.crop(ROOF)),
            ('远臂调整后  ·  实拍', current.crop(ROOF))]
    photo.board('roof-three.png', pics, 520, 384, 3)
    detail = (205, 155, 405, 320)
    photo.board('foot-three.png', [(label, pic.crop(detail)) for label, pic in pics], 420, 347, 3)
    whole = (245, 295, 1650, 830)
    old_side, cam, _ = photo.shipping(BEFORE, 'haven-glass.png')
    new_side, cam2, _ = photo.shipping(folder, 'haven-glass.png')
    assert cam == cam2
    photo.board('ship-pair.jpg', [('调整前  ·  登船侧实拍', old_side.crop(whole)),
                                 ('远臂调整后  ·  登船侧实拍', new_side.crop(whole))], 920, 350, 1)
    result = dict(concept=str(CONCEPT), conceptSHA256=photo.sha(CONCEPT), crop=ROOF,
                  before=prev_source, after=source, camera=new_camera,
                  measurement='Grayscale <122 separates arm from lit deck at fixed rows of the 650px crop; image-space only.',
                  opening={label: opening_at_foot(pic) for label, pic in pics})
    (photo.OUT / 'camera-review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(result['opening'])


if __name__ == '__main__':
    review(Path(sys.argv[1]).resolve(strict=True))
