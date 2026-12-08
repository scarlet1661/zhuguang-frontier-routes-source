"""Find screen-space source samples for the photographed Haven windshield reflection."""
from pathlib import Path

import numpy as np
from PIL import Image

from hangar_reflection_paths import L, geometry, intersect, read_panes, xyz, ue_basis
from diagnose import read, ref, write


def main():
    base = L / 'Automation/Evidence/Canopy642'
    output = base.parent / 'Canopy644'
    output.mkdir(exist_ok=True)
    receipt = read(base / 'wall-response.json')
    inputs = [Path(row['path']) for row in receipt['originals']]
    assert [ref(path) for path in inputs] == receipt['originals']
    present, absent, restored = [np.asarray(Image.open(path).convert('RGB'), dtype=float) for path in inputs]
    original_mask = Path(receipt['mask']['path'])
    assert ref(original_mask) == receipt['mask']
    mask = np.asarray(Image.open(original_mask))
    height, width = mask.shape
    assert present.shape == (height, width, 3)
    camera = read(base / '720/phase-108.json')['presentationMetrics']['samples'][0]
    eye = xyz(camera['eye'])
    front, right, up = ue_basis(xyz(camera['rotation']))
    focal = width / (2 * np.tan(np.deg2rad(camera['fov'] / 2)))
    pane = next(p for p in read_panes() if p[0] == 'part_01822')
    world = L / 'SourceData/RuntimeWorld'
    parts = {p['id']: p for p in read(world / 'import-manifest.json')['parts']}
    diagram = present.astype(np.uint8)
    rows = []
    for index, name in enumerate(('wpart_00329', 'wpart_00281'), start=1):
        py, px = np.nonzero(mask == index)
        ray = front + ((px + .5 - width/2)[:, None]*right - (py + .5 - height/2)[:, None]*up) / focal
        ray /= np.linalg.norm(ray, axis=1, keepdims=True)
        distance, face = intersect(np.broadcast_to(eye, ray.shape), ray, pane[1])
        assert np.all(face >= 0)
        a, b, c = pane[1][face].transpose(1, 0, 2)
        normal = np.cross(b-a, c-a)
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        reflected = ray - 2 * normal * (normal*ray).sum(axis=1, keepdims=True)
        start = eye + distance[:, None] * ray
        part = parts[name]
        path = world / 'FBX' / part['fbx']
        mesh = geometry(path, name)
        vertices = np.asarray(mesh['vertices'])*[100,-100,100] + part['origin']
        distance, _ = intersect(start, reflected, vertices[np.asarray(mesh['polygons'])])
        assert np.isfinite(distance).all()
        delta = start - eye + distance[:, None] * reflected
        depth = delta @ front
        x = np.floor(width/2 + focal*(delta @ right)/depth).astype(int)
        y = np.floor(height/2 - focal*(delta @ up)/depth).astype(int)
        inside = (depth>0) & (x>=0) & (x<width) & (y>=0) & (y<height)
        sx, sy = x[inside], y[inside]
        off = absent[sy,sx]
        on1, on2 = present[sy,sx], restored[sy,sx]
        response = np.minimum(np.abs(on1-off).mean(1), np.abs(on2-off).mean(1))
        noise = np.abs(on1-on2).mean(1)
        label = (response > 6) & (response > 3*noise)
        rows.append(dict(wall=name, rays=len(px), onScreen=int(inside.sum()), behind=int((depth<=0).sum()),
                         uniqueSourcePixels=len(set(zip(sx,sy))), wallToggleResponseSamples=int(label.sum()),
                         responseMedian=float(np.median(response)), restoredNoiseMedian=float(np.median(noise)),
                         source=ref(path)))
        if index == 1:
            diagram[py,px] = [213,102,59]
            diagram[sy,sx] = [247,192,58]
            diagram[sy[label],sx[label]] = [48,218,204]
    image = output/'wall-source-pixels.png'
    Image.fromarray(diagram).save(image)
    write(output/'source-visibility.json',dict(camera=camera, inputs=receipt['originals'], mask=receipt['mask'],
        pane=pane[-1]['fbx'], rows=rows, image=ref(image),
        legend='Software projection on an existing 720p game capture. Orange: theoretical front-pane rays to toggled wall; yellow: sampled on-screen scene colour; cyan: wall-toggle response.',
        criterion='Both visible frames differ from hidden by >6/255 mean absolute RGB and >3x visible-frame repeat difference. Counts refer to pane rays. An unchanged pixel is inconclusive. Does not simulate SSR traversal, depth or normal maps.'))
    print(rows)


if __name__ == '__main__':
    main()
