"""Attribute three independent bin patches in the released berth view for a private 011 replacement."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from bin_shell_seams import digest, evidence, first_hits, lab, read, ue_basis, unpack, write, xyz


def main():
    release = evidence / 'Cluster714/normal/shipping'
    reference = evidence / 'Notch713/rock-group/isolated/uv3/shipping'
    out = evidence / 'Cluster714/bin-wall'
    out.mkdir(exist_ok=True)
    assembly = lab / 'Content/World428/Data/assembly.json'
    manifest = read(evidence / 'OreBin611/admission.json')
    mesh = Path(manifest['fbx'])
    assert digest(mesh) == manifest['sha256']
    regions = {'010': (1208, 351, 1264, 365), '011': (973, 580, 1269, 714),
               '012': (230, 631, 350, 682)}
    triangles = unpack(mesh)['tris'][:, :, [1, 0, 2]]
    scene = {}
    rows = {}
    for row in read(assembly)['pieces']:
        short = row['id'].removeprefix('belt_mine/')
        if short not in regions or row['site'] != 'belt_mine':
            continue
        rows[short] = row
        axes = np.array([row[key] for key in ('xAxisUe', 'yAxisUe', 'zAxisUe')])
        scene[short] = triangles @ axes * row['scale'] + row['locationUeCm']
    assert set(rows) == set(regions) and len({r['visualAsset'] for r in rows.values()}) == 1
    results = {}
    for h in (720, 1080):
        photos, shots, hashes = [], [], []
        for root in (release, reference):
            path = root / str(h) / 'berth-wide.png'
            rec = read(path.with_name('captures.json'))
            assert digest(path) == rec['images'][path.name]
            shots.append(next(s for s in rec['samples'] if s['file'] == path.name))
            photos.append(Image.open(path).convert('RGB'))
            hashes.append(digest(path))
        shot = shots[0]
        for key in ('siteRoot', 'siteCameraCm', 'rotation', 'fov', 'exposure'):
            assert shots[1][key] == shot[key]
        assert all(im.size == (h * 16 // 9, h) for im in photos)
        basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        eye = xyz(shot['siteCameraCm'])
        focal = photos[0].width / 2 / np.tan(np.deg2rad(shot['fov'] / 2))
        marked = photos[0].copy()
        draw = ImageDraw.Draw(marked)
        measures = {}
        for name, box in regions.items():
            x, y, r, b = np.rint(np.array(box) * h / 720).astype(int).tolist()
            _, owners, faces = first_hits(scene, eye, basis, focal, np.arange(x,r)+.5, np.arange(y,b)+.5, h)
            assert (owners == list(scene).index(name)).all(), (name, np.unique(owners))
            crops = [np.asarray(im.crop((x,y,r,b)).convert('L'), dtype=int) for im in photos]
            difference = np.abs(crops[0] - crops[1])
            ids, counts = np.unique(faces, return_counts=True)
            measures[name] = dict(boxXYXY=[x,y,r,b], pixels=int(faces.size),
                sourceTriangleCounts=dict(zip(ids.astype(str), counts.tolist())),
                absLumaDifferenceMedianP95Max=np.percentile(difference,[50,95,100]).tolist())
            color = '#fff274' if name == '011' else '#61e8df'
            draw.rectangle((x,y,r-1,b-1), outline=color, width=2)
            draw.text((x+3,y-17), name, fill='white', stroke_width=2, stroke_fill='black')
        marked.save(out / f'ownership-{h}.png')
        results[h] = dict(photoSHA256=hashes, regions=measures)
    write(out / 'controls.json', dict(assemblySHA256=digest(assembly), sourceSHA256=digest(mesh),
        privateTarget='belt_mine/011', rows=rows, frames=results,
        scope='Exact ownership among the three bin meshes at pixel centres; selected clear patches on the Shipping frames. Control deltas are two unmodified runs, not a visual acceptance threshold.'))
    print({h: {k:v['absLumaDifferenceMedianP95Max'] for k,v in s['regions'].items()} for h,s in results.items()})


if __name__ == '__main__':
    main()
