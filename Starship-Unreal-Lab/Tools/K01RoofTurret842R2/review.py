"""Compare the actual roof shots and broad arm silhouettes in the selected framing."""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from K01RoofTurret842R1 import review as previous

photo = previous.photo
OLD = photo.EVIDENCE / 'K01RoofTurret842R1/shipping/ad0a82d94258/1080'
FBX_HELPER = (TOOLS.parents[1] / 'Starship-Interior/artifacts/gameplay-art/'
              'ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source')
sys.path.insert(0, str(FBX_HELPER))
import k1_fbx


def broad_arm_spans(folder, camera, size):
    """Intersect projected triangles of the green shell with two image scanlines."""
    name = 'SM_K01Def_arm'
    model = k1_fbx.batch_models(folder / (name + '.fbx'), {name})[name]
    assert np.all(model['sizes'] == 3)
    triangles = k1_fbx.triangles(model)[model['mat'] == model['slots'].index('Sage')]
    pivot = photo.read(folder / 'manifest.json')['parts'][name]['pivotCm']
    points = model['V'][model['corners'][triangles]] * [100., -100., 100.] + pivot
    number = r'[-+]?\d+\.?\d*'
    eye = np.array([float(s) for s in re.findall(number, camera['camera'])])
    pitch, yaw, roll = np.radians([float(s) for s in re.findall(number, camera['rotation'])])
    assert abs(roll) < 1.e-6
    forward = np.array([np.cos(pitch)*np.cos(yaw), np.cos(pitch)*np.sin(yaw), np.sin(pitch)])
    right = np.array([-np.sin(yaw), np.cos(yaw), 0.])
    up = np.cross(forward, right)
    relative = points - eye
    scale = size[0] / (2*np.tan(np.radians(camera['fov'])/2)) / (relative @ forward)
    x = size[0]/2 + (relative @ right)*scale - previous.ROOF[0]
    y = size[1]/2 - (relative @ up)*scale - previous.ROOF[1]
    spans = {}
    for line in (300, 308):
        next_x, next_y = np.roll(x, -1, axis=1), np.roll(y, -1, axis=1)
        hits = (y <= line) != (next_y <= line)
        intersections = x[hits] + (line - y[hits]) * (next_x[hits] - x[hits]) / (next_y[hits] - y[hits])
        left, right_edge = np.min(intersections), np.max(intersections)
        spans[line] = dict(left=round(left, 1), right=round(right_edge, 1), width=round(right_edge-left, 1))
    return spans


def compare(current):
    case = current.parents[2]
    current_model = TOOLS / case.name / 'model'
    selected = photo.read(case / 'selected-assets.json')
    assert Path(selected['directory']).name == current.parent.name
    assert photo.sha(current_model / 'SM_K01Def_arm.fbx') == selected['fbxSHA256']
    photo.OUT = case / 'review'
    photo.OUT.mkdir(parents=True, exist_ok=True)
    a, camera, source_a = photo.shipping(OLD, 'roof-service.png')
    b, camera_b, source_b = photo.shipping(current, 'roof-service.png')
    assert a.size == b.size == (1920, 1080) and camera == camera_b
    reference = photo.picture(previous.CONCEPT).resize((650,480),Image.Resampling.LANCZOS)
    panels = [('选定 C 版 · 概念',reference),('上一版 · 实拍',a.crop(previous.ROOF)),
              ('本版 · 实拍',b.crop(previous.ROOF))]
    photo.board('roof-compare.jpg', panels, 540, 399, 3)
    detail = (105,145,391,376)
    photo.board('arm-detail.jpg', [(label,pic.crop(detail)) for label,pic in panels], 403,326,3)
    first, cam1, _ = photo.shipping(OLD, 'haven-glass.png')
    second, cam2, _ = photo.shipping(current, 'haven-glass.png')
    assert cam1 == cam2
    crop = (245,295,1650,830)
    photo.board('boarding-compare.jpg',[('上一版 · 登船侧实拍',first.crop(crop)),
                                         ('本版 · 登船侧实拍',second.crop(crop))], 920,350,1)
    stats = {revision: broad_arm_spans(TOOLS / revision / 'model', camera, a.size)
             for revision in ('K01RoofTurret842R1',case.name)}
    evidence = dict(before=source_a,after=source_b,camera=camera,crop=previous.ROOF,
                    reference=str(previous.CONCEPT),referenceSha256=photo.sha(previous.CONCEPT),
                    referenceVisualEdgeReadPx={300:[142,236],308:[139,236]},
                    broadArmProjectedPx=stats)
    (photo.OUT/'camera-review.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    print(stats)


if __name__ == '__main__':
    compare(Path(sys.argv[1]).resolve(strict=True))
