"""Project two environment rocks' shadows onto the recorded MAIN585 approach frame."""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from compare_rock_relief import mesh_delta, sample_region
from diagnose import A, E, L, read, ref, sha, write

sys.path.insert(0, str(L / 'Tools/Foundation574'))
from check_views import ue_basis, xyz


def geometry(path):
    return mesh_delta.arrays(mesh_delta.k.read(path))


def cast_parallel(receivers, triangles, to_light):
    """Intersect parallel receiver rays with both sides of the caster mesh."""
    hit = np.zeros(receivers.shape[:2], dtype=bool)
    across = np.cross(to_light, [0., 0., 1.])
    across /= np.linalg.norm(across)
    axes = np.array([across, np.cross(to_light, across), to_light])
    points = receivers @ axes.T
    for tri in triangles @ axes.T:
        a, b, c = tri
        ab, ac = b-a, c-a
        det = ab[0]*ac[1] - ab[1]*ac[0]
        if abs(det) < 1e-8:
            continue
        low, high = tri.min(0), tri.max(0)
        test = (~hit & (points[..., 0] >= low[0]) & (points[..., 0] <= high[0])
                & (points[..., 1] >= low[1]) & (points[..., 1] <= high[1]))
        rows, cols = np.nonzero(test)
        p = points[rows, cols] - a
        u = (p[:, 0]*ac[1] - p[:, 1]*ac[0]) / det
        v = (ab[0]*p[:, 1] - ab[1]*p[:, 0]) / det
        inside = (u >= 0) & (v >= 0) & (u+v <= 1) & (u*ab[2]+v*ac[2]-p[:, 2] > .1)
        hit[rows[inside], cols[inside]] = True
    return hit


def main():
    capture = L / 'Automation/Evidence/RockEnvironment585/terminal/shipping/720'
    phase = capture / 'phase-108.json'
    metrics = read(phase)['presentationMetrics']
    shot = next(s for s in metrics['samples'] if s['file'] == 'near-exterior-after.png')
    original = capture / shot['file']
    assert sha(original) == read(capture / 'originals.json')[original.name]
    frame = Image.open(original).convert('RGB')
    assert frame.size == (1280,720)
    root_pos, rot, scale = shot['siteRoot'].split('|')
    root = ue_basis(xyz(rot))
    eye = xyz(shot['siteCameraCm'])
    assert np.allclose((xyz(shot['camera']) - xyz(root_pos)) @ root.T, eye, atol=.005, rtol=0)
    assert np.allclose(xyz(scale), 1)
    basis = ue_basis(xyz(shot['rotation'])) @ root.T
    focal = frame.width / (2*np.tan(np.deg2rad(shot['fov']/2)))
    light_file = E / 'scene-lights-native/read.json'
    light = next(l for l in read(light_file)['lights'] if l['actor'] == 'DirectionalLight_1')
    assert light['priority'] == 0 and light['castShadows']
    to_light = -ue_basis(light['rotation'])[0] @ root.T
    sun = np.array(read(L/'Automation/Evidence/Environment571/sky-reference.json')['siteDirectionToStar'])
    layout_file = L / 'Content/World428/Data/environment571.json'
    layout = read(layout_file)
    mother_path = A / 'ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0/fbx/SM_W14_MotherRock.fbx'
    mother = geometry(mother_path)
    board = frame.copy()
    out = E / 'approach-shadows'
    out.mkdir(exist_ok=True)
    data = []
    cases = [('A00', (260,236,411,344), (307,276), (375,276), '#7cf3fe'),
             ('A12', (492,171,625,228), (566,195), (527,195), '#ffce79')]
    for instance, rect, dark, bright, color in cases:
        row = next(r for r in layout['instances'] if r['id'] == instance)
        recorded = next(r for r in metrics['environment']['pieces'] if r['id'].endswith('/'+instance))
        assert recorded['visible'] and np.allclose([recorded[a] for a in 'xyz'],row['locationUeCm'])
        src = layout['assets'][row['mesh']]
        path = L.parent / src['source']
        assert sha(path) == src['sourceSHA']
        caster = geometry(path)['triangles'][:, :, [1, 0, 2]]
        if instance == 'A00':
            active_path = A / 'ART-WORLD-13-belt-mine-rocks-v1/candidate-rockmain-p1/fbx/SM_W04_Mine_RockMain.fbx'
            assert 'RockMain583' in recorded['asset']
            assert np.array_equal(caster,geometry(active_path)['triangles'][:, :, [1,0,2]])
        orientation = np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
        caster = caster @ orientation * row['scale'] + row['locationUeCm']
        depth,_ = sample_region(mother, eye, basis, focal, rect, sun)
        assert np.isfinite(depth).all()
        x0,y0,x1,y1 = rect
        yy,xx = np.mgrid[y0:y1,x0:x1]
        rays = basis[0] + (xx[...,None]+.5-640)/focal*basis[1] - (yy[...,None]+.5-360)/focal*basis[2]
        points = eye + depth[...,None]*rays
        mask = cast_parallel(points, caster, to_light)
        star_cast = cast_parallel(points, caster, sun)
        strip = mask[dark[1]-y0]
        boundaries = (np.flatnonzero(strip[1:] != strip[:-1]) + x0 + 1).tolist()
        mask_image = Image.fromarray(mask.astype('uint8')*255)
        edge = np.asarray(mask_image.filter(ImageFilter.MaxFilter(3))) > np.asarray(mask_image.filter(ImageFilter.MinFilter(3)))
        board.paste(color, rect, Image.fromarray(edge))
        draw = ImageDraw.Draw(board)
        draw.text((x0+3,y0+2),instance,fill=color,stroke_width=1,stroke_fill='black')
        probes = []
        for (x,y) in (dark,bright):
            probes.append(dict(pixel=[x,y],predictedShadow=bool(mask[y-y0,x-x0]),shippingRGB=frame.getpixel((x,y))))
        data.append(dict(instance=instance,source=ref(path),activeAsset=recorded['asset'],roi=rect,
                         secondLightShadowPixels=int(mask.sum()),starShadowPixels=int(star_cast.sum()),
                         probes=probes,scanY=dark[1],predictedEdgesX=boundaries))
    board.save(out/'predicted-shadow-boundaries.png')
    write(out/'trace.json',dict(original=ref(original),receipt=ref(phase),layout=ref(layout_file),
          lightSource=ref(light_file),receiver=ref(mother_path),image=ref(out/'predicted-shadow-boundaries.png'),
          lightingLogic=ref(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFlightVisuals.cpp'),
          interpretation='The near-side large and small patches follow the predicted shadows of environment rocks A00 and A12 under the fixed secondary directional light. The same casters do not shade either ROI along the adopted star direction. Keep these shapes out of rock albedo and geometry briefs.',
          method='Original capture camera. CPU parallel rays from source-mesh receiver to two specific casters. Only outlines inside the two ROIs are drawn.',
          limitation='Does not toggle a lamp in Shipping or reproduce soft-shadow filtering. Other dark regions are outside this diagnosis.',
          measurements=data))
    for r in data:
        print(r['instance'],r['probes'],r['scanY'],r['predictedEdgesX'],r['starShadowPixels'])


if __name__ == '__main__':
    main()
