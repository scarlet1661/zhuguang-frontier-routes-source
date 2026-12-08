"""Identify striped rocks in the published long approach using native triangles and camera."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools'))
from Foundation574.check_views import ue_basis, xyz
from Workflow.builds import load, write, digest


def project(layout, meshes, frame, size):
    width, height = size
    eye = xyz(frame['siteCameraCm'])
    root = ue_basis(xyz(frame['siteRoot'].split('|')[1]))
    basis = ue_basis(xyz(frame['rotation'])) @ root.T
    focal = width / (2 * np.tan(np.deg2rad(frame['fov'] / 2)))
    masks = {}
    for row in layout['instances']:
        axes = np.array([row[k] for k in ('xAxisUe', 'yAxisUe', 'zAxisUe')])
        mask = Image.new('1', size)
        draw = ImageDraw.Draw(mask)
        for section in meshes[row['asset']]:
            x, y, z = np.array(section['vertices']).T
            position = np.column_stack((-y, x, z)) @ axes * row['scale'] + row['locationUeCm']
            local = (position - eye) @ basis.T
            depth = local[:, 0]
            if depth.max() <= 0:
                continue
            if depth.min() <= 0:
                raise ValueError('Near-plane clipping required for ' + row['id'])
            pixels = np.rint(np.column_stack((width/2 + focal*local[:, 1]/depth, height/2 - focal*local[:, 2]/depth))).astype(int)
            for face in np.reshape(section['indices'], (-1, 3)):
                draw.polygon([tuple(p) for p in pixels[face].tolist()], fill=1)
        if mask.getbbox():
            masks[row['id']] = mask
    return masks


def main():
    evidence = LAB / 'Automation/Evidence'
    layout_path = LAB / 'Content/World428/Data/environment571.json'
    native = evidence / 'Rock568/native-main/reload.json'
    layout = load(layout_path)
    meshes = {p['asset']: p['sections'] for p in load(native)['parts']}
    out = evidence / 'Environment667'
    out.mkdir(exist_ok=True)
    result = {'layoutSHA': digest(layout_path), 'nativeGeometrySHA': digest(native), 'views': {}}
    # Tight, hand-selected windows around the two detached silhouettes on black sky in MAIN665 720p.
    windows = ((295, 47, 457, 177), (320, 189, 431, 263))
    for height in (720, 1080):
        directory = evidence / f'Foreground665/terminal/shipping/{height}'
        camera = directory / 'phase-108.json'
        frame = next(f for f in load(camera)['presentationMetrics']['samples'] if f['file'] == 'approach-far.png')
        image = Image.open(directory/frame['file']).convert('RGB')
        masks = project(layout, meshes, frame, image.size)
        lum = np.asarray(image.convert('L'))
        picked = []
        for window in windows:
            x, y, r, b = [round(v * height/720) for v in window]
            actual = lum[y:b,x:r] > 16
            scored = []
            for key, mask in masks.items():
                visible = np.asarray(mask)[y:b,x:r]
                intersection = int((visible & actual).sum())
                if intersection:
                    scored.append((intersection/int((visible | actual).sum()), key, intersection))
            scores = sorted(scored, reverse=True)
            picked.append(dict(window=[x,y,r,b], matchingSilhouettes=scores[:4], imagePixelsAbove16=int(actual.sum())))
        result['views'][str(height)] = dict(imageSHA=digest(directory/frame['file']), cameraSHA=digest(camera), windows=picked)
    write(out/'far-rocks.json',result)
    print(result['views'])


if __name__ == '__main__':
    main()
