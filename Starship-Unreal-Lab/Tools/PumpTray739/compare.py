"""Check the selected service bench against its actual supports and matching Shipping photos."""
import sys

import numpy as np
from PIL import Image

from review import BEFORE, LAB, NAME, OBSERVER, OUT, REL, digest, read, write
from PumpMount739.compare import pair

ART = LAB.parent / 'Starship-Interior/artifacts/gameplay-art'
sys.path.insert(0, str(ART / 'ART-K01-03-service-tools-v1/source-p0'))
from fbx_raw import find, parse_fbx


def mesh(path):
    objects = find(parse_fbx(str(path)), 'Objects')[0][2]
    geometry, = find(objects, 'Geometry')
    pos = np.array(find(geometry[2], 'Vertices')[0][1][0]).reshape(-1, 3) * [100., -100., 100.]
    return pos, np.array(find(geometry[2], 'PolygonVertexIndex')[0][1][0])


def connected_parts(pos, ix):
    from collections import defaultdict
    ix = ix.reshape(-1, 3)
    assert (ix[:, :2] >= 0).all() and (ix[:, 2] < 0).all()
    ix[:, 2] = -1 - ix[:, 2]
    neighbours = defaultdict(set)
    for a, b, c in ix:
        neighbours[a].update((b, c))
        neighbours[b].update((a, c))
        neighbours[c].update((a, b))
    pending = set(neighbours)
    parts = []
    while pending:
        found = {pending.pop()}
        stack = list(found)
        while stack:
            group = neighbours[stack.pop()] & pending
            pending.difference_update(group)
            found.update(group)
            stack.extend(group)
        parts.append(pos[ix[np.isin(ix[:, 0], list(found))]])
    return sorted(parts, key=lambda tris: np.ptp(tris[:, :, 0]))


def first_surface(triangles, axis, first, second):
    a, b, c = triangles.transpose(1, 0, 2)
    i, j = [n for n in range(3) if n != axis]
    u, v = b - a, c - a
    det = u[:, i] * v[:, j] - u[:, j] * v[:, i]
    good = abs(det) > 1e-8
    u, v, a, det = u[good], v[good], a[good], det[good]
    dx, dy = first - a[:, i], second - a[:, j]
    ku = (dx * v[:, j] - dy * v[:, i]) / det
    kv = (u[:, i] * dy - u[:, j] * dx) / det
    inside = (ku >= -1e-6) & (kv >= -1e-6) & (ku + kv <= 1.000001)
    return (a[:, axis] + ku * u[:, axis] + kv * v[:, axis])[inside].max()


def intersects_box(tri, low, high):
    # Separating axis test for a triangle and the entire swept drawer bounding box.
    if (tri.max(axis=0) < low).any() or (tri.min(axis=0) > high).any():
        return False
    centered = tri - (low + high) / 2
    half = (high - low) / 2
    edges = np.roll(tri, -1, axis=0) - tri
    axes = [np.cross(edges[0], edges[1]), *(np.cross(edge, axis) for edge in edges for axis in np.eye(3))]
    for axis in axes:
        radius = abs(axis) @ half
        values = centered @ axis
        if values.min() > radius + 1e-8 or values.max() < -radius - 1e-8:
            return False
    return True


def area(points):
    p = np.asarray(points)
    return abs(p[:, 0] @ np.roll(p[:, 1], -1) - p[:, 1] @ np.roll(p[:, 0], -1)) * .5


def overlap_with_triangle(polygon, triangle):
    def cross(a, b):
        return a[0]*b[1] - a[1]*b[0]
    a, b, c = triangle
    side = np.sign(cross(b-a, c-a))
    if not side:
        return 0.
    for start, end in zip(triangle, np.roll(triangle, -1, axis=0)):
        clipped = []
        for p, q in zip(polygon, np.roll(polygon, -1, axis=0)):
            dp, dq = [side*cross(end-start, point-start) for point in (p,q)]
            if dp >= 0:
                clipped.append(p)
            if (dp < 0) != (dq < 0):
                clipped.append(p + dp/(dp-dq)*(q-p))
        if len(clipped) < 3:
            return 0.
        polygon = clipped
    return area(polygon)


def fit():
    pan, frame = connected_parts(*mesh(OUT / (NAME + '.fbx')))
    for x in (-8.0, .1, 8.1):
        for y in (23.28, 23.68, 24.10):
            floor = first_surface(pan, 2, x, y)
            assert abs(floor + 2.12) < .002 and first_surface(frame, 2, x, y) < floor
    depth = first_surface(pan, 1, -17, -.26) - first_surface(pan, 1, -5, -.26)
    assert abs(depth - 2.72) < .002
    low, high = pan.min(axis=(0, 1)), pan.max(axis=(0, 1))
    travel = 17.
    assert low[1] + travel > frame[:, :, 1].max()
    assert not any(intersects_box(tri, low, high + [0, travel, 0]) for tri in frame)

    supports = {}
    for path, rotation, offset in (
        (OUT.parent/'PumpMount739r1/fbx/part_01693_LOD0.fbx', 1, (0, 0, 30)),
        (OUT.parent/'PumpCore738r3/SM_K01_C02_Saddle.fbx', -1, (-26, 19, 4.5)),
    ):
        points, faces = mesh(path)
        points = points * [rotation, rotation, 1] + offset
        assert abs(points[:, 2].min() - 4.5) < .01
        feet = np.unique(points[np.isclose(points[:, 2], 4.5, atol=.01), :2], axis=0)
        gaps = [4.5 - first_surface(frame, 2, x, y) for x, y in feet]
        assert min(gaps) > -.01 and abs(first_surface(frame, 2, *feet.mean(axis=0)) - 4.5) < .01
        support = dict(bottomVertices=len(feet), atDeckHeight=sum(int(abs(g)<.01) for g in gaps),
                       shipZcm=81.5, sourceSHA=digest(path))
        if path.stem == 'SM_K01_C02_Saddle':
            # The shelf edge is chamfered. Measure actual bearing area of the plate at Z 81.5.
            polygons = [points[np.where(face<0, -1-face, face)] for face in np.split(faces, np.flatnonzero(faces<0)[:-1]+1)]
            plate, = [polygon[:, :2] for polygon in polygons if np.max(abs(polygon[:, 2] - 4.5)) < .001]
            flats = frame[np.all(abs(frame[:, :, 2] - 4.5) < .001, axis=1), :, :2]
            contact = sum(overlap_with_triangle(plate, triangle) for triangle in flats)
            support.update(plateAreaCm2=round(area(plate), 3), flatContactAreaCm2=round(contact, 3),
                           contactPercent=round(100*contact/area(plate), 2), maxEdgeBreakGapCm=round(max(gaps), 3))
        else:
            assert all(abs(g)<.01 for g in gaps)
        supports[path.stem] = support
    return dict(connectedSolids=2, visibleBowlFloorShipZcm=74.88, verticalRaysThroughPort=9,
                fingerCupDepthCm=round(float(depth), 2), clearForwardTranslationCm=travel,
                sweptDrawerBoxHitsFixedFrame=False, supportContacts=supports, playerOperable=False)


def photos(height):
    old, new = [folder/str(height) for folder in (BEFORE, OUT)]
    a, b = [read(p/'captures.json') for p in (old, new)]
    assert a['clientSha256'] == b['clientSha256'] == read(OBSERVER/'build.json')['sha256']
    assert a['samples'] == b['samples'] and digest(old/'crew-seed.json') == digest(new/'crew-seed.json')
    phase, safety = read(new/'phase-110.json'), read(new/'client-safety.json')
    assert phase['passed'] and phase['presentationMetrics']['normalEntry'] and safety['exitCode'] == 0
    assert safety['windows'] == safety['endpoints'] == 0 and not any(phase[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
    def installed(save):
        return [row for row in save['economy']['ledger'] if row.get('kind') == 'pump_install']
    final = read(new/'repaired.json')
    assert installed(final) == installed(read(old/'repaired.json')) and final['voyage']['resolved']
    assert len(installed(final)) == 1 + len(installed(read(new/'crew-seed.json')))

    name = 'pump-ready.png'
    paths = [p/name for p in (old, new)]
    assert [digest(p) for p in paths] == [m['images'][name] for m in (a, b)]
    images = [Image.open(p).convert('RGB') for p in paths]
    assert all(im.size == (height*16//9, height) for im in images)
    rect = (434, 310, 967, 720) if height == 720 else (465, 535, 867, 720)
    crop = tuple(round(n*height/720) for n in rect)
    board = 'service-pair-720.png' if height == 720 else 'detail-pair-1080.png'
    pair([im.crop(crop) for im in images], ['改前 · 原检修台', 'B 款 · 前抽接液盘'], OUT/board)
    return dict(clientSHA=b['clientSha256'], seedSHA=digest(new/'crew-seed.json'),
                camera=next(row for row in b['samples'] if row['file'] == name),
                before=paths[0].relative_to(LAB).as_posix(), after=paths[1].relative_to(LAB).as_posix(),
                sha256=[digest(p) for p in paths], board=board, nativePixelCrop=crop,
                repairCompleted=True, pumpInstallEntriesAdded=1)


if __name__ == '__main__':
    native = read(OUT/'reopen.json')
    assert native == read(OUT/'import.json') and native[NAME]['simpleCollision'] == 0
    before, after = [read(p/'combined/files.json') for p in (BEFORE, OUT)]
    assert before.items() <= after.items() and dict(after.items() - before.items()) == read(OUT/'bundle/files.json')
    host = read(OUT/'host-restored.json')
    assert host['isolatedHostAssetAbsent'] and host['sha256'] == digest(LAB/REL)
    write(OUT/'review.json', dict(stage='Isolated ordinary Shipping, fixed frame and removable catch pan',
          native=native, fit=fit(), host=host, resolutions={str(h): photos(h) for h in (720,1080)},
          modelView=dict(file='open-pan-CPU.png', sha256=digest(OUT/'open-pan-CPU.png'),
                         renderer='Blender Cycles CPU', forwardTranslationCm=14,
                         source='C02-service-tray-B.blend', sourceSHA=digest(OUT/'C02-service-tray-B.blend')),
          desktopInstalled=False, desktopVersion='MAIN738'))
