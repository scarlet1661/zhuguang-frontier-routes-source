"""Compare the protected corners of the installed mother rock when a display FBX arrives."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from left_face_clearance700 import digest, evidence, out, read, ue_basis, unpack, write, xyz


def signature(mesh, index):
    # Start at the same corner even if FBX reorders faces/rotates their indices.
    # Preserve winding and each corner's own normal and UV.
    corners = [tuple(v) for v in mesh['tris'][index]]
    start = corners.index(min(corners))
    order = [(start + i) % 3 for i in range(3)]
    geometry = tuple(corners[j] for j in order)
    appearance = (tuple(mesh['normals'][index, order].flat), tuple(mesh['uv'][index, order].flat),
                  mesh['names'][mesh['slots'][index]])
    return geometry, appearance


def inspect(reference, candidate, locked):
    faces = Counter(signature(candidate, i) for i in range(len(candidate['tris'])))
    geometry = Counter()
    for (shape, _), count in faces.items():
        geometry[shape] += count
    missing, changed = [], []
    deferred = []
    for i in locked:
        key = signature(reference, i)
        if faces[key]:
            faces[key] -= 1
            geometry[key[0]] -= 1
        else:
            deferred.append((i, key[0]))
    for i, shape in deferred:
        if geometry[shape]:
            changed.append(i)
            geometry[shape] -= 1
        else:
            missing.append(i)
    return dict(checked=len(locked), missingOrRewound=missing, differentNormalUVOrSlot=changed,
                sameSlotOrder=reference['names'] == candidate['names'])


def run(path):
    scope = read(out/'face-scope.json')
    base = Path(scope['source'])
    assert digest(base) == scope['sha256']
    mesh = unpack(base)
    selected = set(scope['editableFaces'])
    locked = [i for i in range(len(mesh['tris'])) if i not in selected]
    if path:
        result = inspect(mesh, unpack(path), locked)
        print(result)
        return not (result['missingOrRewound'] or result['differentNormalUVOrSlot']) and result['sameSlotOrder']

    previous = read(evidence/'Rim621/admission.json')
    old = Path(previous['fbx'])
    assert digest(old) == previous['fbxSHA']
    old_mesh = unpack(old)
    np.testing.assert_array_equal(mesh['tris'], old_mesh['tris'])
    np.testing.assert_array_equal(mesh['uv'], old_mesh['uv'])
    np.testing.assert_array_equal(mesh['slots'], old_mesh['slots'])
    assert mesh['names'] == old_mesh['names']
    changed = set(np.flatnonzero(np.any(mesh['normals'] != old_mesh['normals'], axis=(1, 2))).tolist())
    result = inspect(mesh, old_mesh, locked)
    assert len(changed) == read(evidence/'Foreground660/review.json')['changedFaces']
    assert not result['missingOrRewound'] and set(result['differentNormalUVOrSlot']) == changed - selected
    # The positive control also crosses FBX triangle order and cyclic vertex ordering.
    same = dict(mesh)
    for field in ('tris', 'uv', 'normals'):
        same[field] = np.roll(mesh[field][::-1], 1, axis=1)
    same['slots'] = mesh['slots'][::-1]
    control = inspect(mesh, same, locked)
    assert control['sameSlotOrder'] and not control['missingOrRewound'] and not control['differentNormalUVOrSlot']
    image_dir = evidence/'Access698/normal/shipping/720/mine'
    photo = image_dir/'approach-near.png'
    assert digest(photo) == read(image_dir/'captures.json')['images'][photo.name]
    shot = next(s for s in read(image_dir/'phase-108.json')['presentationMetrics']['samples'] if s['file'] == photo.name)
    basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    image = Image.open(photo).convert('RGB')
    draw = ImageDraw.Draw(image)
    for indices, colour in ((selected, '#ffce65'), (changed, '#46e8e2')):
        tris = mesh['tris'][sorted(indices)][:, :, [1, 0, 2]] * .01
        cam = (tris - xyz(shot['siteCameraCm']) / 100) @ basis.T
        assert cam[:, :, 0].min() > 0
        w, h = image.size
        focal = w / 2 / np.tan(np.deg2rad(shot['fov'] / 2))
        for tri in cam:
            xy = [(round(w/2 + focal * y/x), round(h/2 - focal * z/x)) for x, y, z in tri]
            draw.line(xy + xy[:1], fill=colour, width=1)
    image.save(out/'seam-and-scope-720.png')
    write(out/'protected-corners-control.json', dict(
        installedSHA=scope['sha256'], previousRimSHA=previous['fbxSHA'], nativePhotoSHA=digest(photo),
        editable=len(selected), protected=len(locked), knownSeamFaces=sorted(changed),
        seamFacesInEditableScope=sorted(changed & selected), oldRimComparison=result,
        reorderedInstalledControl=control, note='Exact source-corner comparison. A reported delta needs inspection before import. Does not certify the new geometry or in-game appearance.'))
    print(f'{len(locked)} protected faces; {len(changed)} historical seam faces; {len(changed & selected)} in edit scope')
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fbx', type=Path, nargs='?')
    raise SystemExit(0 if run(parser.parse_args().fbx) else 1)
