"""Locate the sealed bin roofs in a recorded, full-frame belt-mine berth view."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools/Rock568'))
import mesh_delta

ART = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
BASE = ART / 'candidate-main-p0'
EVIDENCE = LAB / 'Automation/Evidence'


def read(path):
    return json.loads(path.read_bytes())


def ref(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def roof_mask(triangles, up_faces, rows, camera, width, height):
    """Depth-test all triangles of all three bins, including the lip and shell."""
    eye = np.array(camera['siteEyeCm'])
    axes = np.array([camera[k] for k in ('siteForward', 'siteRight', 'siteUp')])
    focal = width / (2 * np.tan(np.deg2rad(camera['horizontalFov'] / 2)))
    zbuffer = np.full((height, width), np.inf)
    owners = np.full((height, width), -1, dtype=int)
    for row in rows:
        number = int(row['id'].split('/')[1])
        basis = np.array([row[k] for k in ('xAxisUe', 'yAxisUe', 'zAxisUe')])
        world = triangles @ basis * row['scale'] + row['locationUeCm']
        rays = (world - eye) @ axes.T
        assert rays[:, :, 0].min() > 0, 'berth pose requires near-plane clipping'
        projected = rays[:, :, 1:] / rays[:, :, :1] * [focal, -focal] + [width/2, height/2]
        for face, corners in enumerate(projected):
            x0, y0 = np.maximum(np.floor(corners.min(axis=0)).astype(int), [0, 0])
            x1, y1 = np.minimum(np.ceil(corners.max(axis=0)).astype(int), [width, height])
            if x1 <= x0 or y1 <= y0:
                continue
            a, b, c = corners
            ba, ca = b - a, c - a
            det = ba[0]*ca[1] - ba[1]*ca[0]
            if abs(det) < 1e-8:
                continue
            y, x = np.mgrid[y0:y1, x0:x1]
            dx, dy = x + .5 - a[0], y + .5 - a[1]
            u = (dx*ca[1] - dy*ca[0]) / det
            v = (ba[0]*dy - ba[1]*dx) / det
            w = 1 - u - v
            inside = (u >= 0) & (v >= 0) & (w >= 0)
            z = rays[face, :, 0]
            inv_depth = w/z[0] + u/z[1] + v/z[2]
            depth = np.full_like(inv_depth, np.inf)
            np.divide(1, inv_depth, out=depth, where=inside)
            dst = zbuffer[y0:y1, x0:x1]
            front = depth < dst
            dst[front] = depth[front]
            owners[y0:y1, x0:x1][front] = number if face in up_faces else -1
    return owners


def location_witness(triangles, faces, rows, camera):
    """One optional mounting centre visible on two bins. Report other-bin self-occlusion."""
    xy = np.array([212., 212.])
    for face in faces:
        a, b, c = triangles[face]
        u, v = np.linalg.solve(np.column_stack((b[:2]-a[:2], c[:2]-a[:2])), xy-a[:2])
        if min(u, v, 1-u-v) > 0:
            point = a + u*(b-a) + v*(c-a)
            break
    else:
        raise ValueError('Mounting centre does not land inside a roof face')
    basis = np.array([camera[k] for k in ('siteForward','siteRight','siteUp')])
    eye = np.array(camera['siteEyeCm'])
    focal = 640/np.tan(np.deg2rad(camera['horizontalFov']/2))
    def site(row, points):
        axes = np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
        return points @ axes * row['scale'] + row['locationUeCm']
    triangles_site = np.concatenate([site(row, triangles) for row in rows])
    a, b, c = triangles_site.transpose(1,0,2)
    edges1, edges2 = b-a, c-a
    result = {}
    for row in rows:
        ray = site(row, point)-eye
        cross = np.cross(ray, edges2)
        det = np.sum(edges1*cross, axis=1)
        good = np.abs(det) > 1e-8
        inv = np.divide(1.,det,out=np.zeros_like(det),where=good)
        t = eye-a
        u = np.sum(t*cross,axis=1)*inv
        cross2 = np.cross(t, edges1)
        v = (cross2 @ ray)*inv
        depth = np.sum(edges2*cross2,axis=1)*inv
        hits = good & (u>=0) & (v>=0) & (u+v<=1) & (depth>0)
        q = basis @ ray
        screen = [640+focal*q[1]/q[0], 360-focal*q[2]/q[0]]
        result[row['id']] = dict(pixel720=np.round(screen,1).tolist(),
            inFrame=bool(0<=screen[0]<1280 and 0<=screen[1]<720),
            firstSurfaceMatches=bool(abs(depth[hits].min()-1)*np.linalg.norm(ray)<.02))
    return dict(localCm=np.round(point,3).tolist(), sourceFace=int(face), instances=result)


def main():
    output = EVIDENCE / 'OreBin611'
    output.mkdir(exist_ok=True)
    path = BASE / 'fbx/SM_W04_Mine_OreBin.fbx'
    mesh = next(n for n in mesh_delta.k.read(path)['top'] if n.name == 'Objects').one('Geometry')
    value = lambda node, key: mesh_delta.k.value(node.one(key).props[0])
    vertices = value(mesh, 'Vertices').reshape(-1, 3)
    raw = value(mesh, 'PolygonVertexIndex').reshape(-1, 3)
    assert (raw[:, :2] >= 0).all() and (raw[:, 2] < 0).all()
    triangles = vertices[np.where(raw < 0, -raw - 1, raw)][:, :, [1, 0, 2]]
    faces = np.flatnonzero((triangles[:, :, 2].max(1) == 3160) & (triangles[:, :, 2].min(1) == 2800)).tolist()
    assert len(faces) == 12 and (value(mesh.one('LayerElementMaterial'), 'Materials')[faces] == 1).all()
    assembly = LAB / 'Content/World428/Data/assembly.json'
    rows = [r for r in read(assembly)['pieces'] if r['site'] == 'belt_mine' and r['asset'].endswith('/SM_W04_Mine_OreBin')]
    assert [r['id'] for r in rows] == ['belt_mine/010', 'belt_mine/011', 'belt_mine/012']
    views = read(EVIDENCE / 'Surface577/views.json')['views']
    camera = next(v for v in views if v['name'] == 'berth-wide-after.png' and v['height'] == 720)
    shots = EVIDENCE / 'RockMaterial578/terminal/shipping/720'
    shot = shots / camera['name']
    assert read(shots / 'originals.json')[shot.name] == ref(shot)['sha256']
    s = next(s for s in read(shots / 'phase-108.json')['presentationMetrics']['samples'] if s['file'] == shot.name)
    assert s['exposure'] == camera['exposure'] and s['fov'] == camera['horizontalFov']
    image = Image.open(shot).convert('RGB')
    assert image.size == (1280, 720)
    owners = roof_mask(triangles, set(faces), rows, camera, *image.size)
    witness = location_witness(triangles, faces, rows, camera)
    shaded = image.copy()
    counts = {}
    for number, color in [(10, '#fff099'), (11, '#77ffe9'), (12, '#ffab72')]:
        mask = Image.fromarray((owners == number).astype('uint8') * 255)
        bounds = mask.getbbox()
        if not bounds:
            counts[str(number)] = dict(projectedPixels=0)
            continue
        edge = np.asarray(mask.filter(ImageFilter.MaxFilter(5))) > np.asarray(mask.filter(ImageFilter.MinFilter(3)))
        shaded.paste(color, mask=Image.fromarray(edge))
        counts[str(number)] = dict(projectedPixels=int((owners == number).sum()), boundsExclusive=bounds)
    out_img = output / 'berth-wide-roofs-720.png'
    legend = ImageDraw.Draw(shaded)
    for position in witness['instances'].values():
        if position['inFrame'] and position['firstSurfaceMatches']:
            x, y = position['pixel720']
            legend.ellipse((x-5,y-5,x+5,y+5),outline='#ffffff',width=2)
    legend.rectangle((12, 62, 418, 90), fill='#1a2632')
    legend.text((21, 70), 'ROOFS   010 / YELLOW    011 / CYAN    012 / ORANGE', fill='white')
    shaded.save(out_img)
    native = LAB / 'Content/World428/Finish563/Meshes/SM_W04_Mine_OreBin.uasset'
    data = dict(source=ref(path), runtimeVisual=ref(native), assembly=ref(assembly), rows=rows,
                protectedQuery=ref(LAB / 'Content/World428/Placed/SM_W04_Mine_OreBin.uasset'),
                roofTriangles=faces, triangleCount=len(triangles), rimLocalZcm=2800, apexLocalZcm=3160,
                localRoofRadiusCm=1010, localAxes='WORLD FBX raw (y,x,z) to UE piece centimetres',
                capture=ref(shot), camera=camera, overlay=ref(out_img), perInstance=counts,
                optionalCentre=witness,
                scope='Depth-tested against all three complete bins. Counts clipped to the viewport; other scene geometry and HUD are not subtracted. Overlay is an annotation of the unchanged ordinary frame.')
    (output / 'scope.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(counts)


if __name__ == '__main__':
    main()
