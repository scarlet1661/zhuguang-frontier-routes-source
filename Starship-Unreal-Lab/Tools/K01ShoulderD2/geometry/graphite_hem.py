"""Paint the low-gloss graphite hem on the closed D2 cheeks, using their existing UV fold."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
DONOR = HERE / 'continuous-flush'
LOW_U, FOLD_U, TEST_U = .148, .160, .176
GRAPHITE = np.array([38, 42, 41])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paint(textures, stations):
    changes = {}
    for src in sorted((DONOR/'textures').glob('*.png')):
        dest = textures / src.name
        if src.stem not in ('T_K01_D2_Cheek_BC', 'T_K01_D2_Cheek_ORM'):
            shutil.copyfile(src, dest)
            continue
        before = np.asarray(Image.open(src).convert('RGB'))
        values = before.astype(float)
        height, width = before.shape[:2]
        center = np.arange(width) + .5
        row_v = 1 - (np.arange(height)+.5)/height
        upper = np.interp(row_v, stations[:,0], stations[:,1])
        # Pixel coverage gives a sub-texel paint edge without changing material or normals.
        coverage = np.clip(np.minimum(center-LOW_U*width, upper[:,None]*width-center)+.5, 0, 1)
        alpha = coverage[:, :, None]
        if src.stem.endswith('_BC'):
            grain = (values-np.array([120, 135, 129])).mean(axis=2, keepdims=True)
            new_values = GRAPHITE + grain*.38
        else:
            new_values = values.copy()
            new_values[:, :, 1] = 255*.53 + .5*(values[:, :, 1]-255*.57)
        after = np.rint(np.clip(values*(1-alpha) + new_values*alpha, 0, 255)).astype('uint8')
        Image.fromarray(after).save(dest)
        changed = np.any(after != before, axis=2)
        xs = np.nonzero(changed)[1]
        assert len(xs) and not changed[coverage==0].any()
        changes[src.stem] = dict(columns=[int(xs.min()), int(xs.max())], changedTexels=int(changed.sum()))
    return changes


def sample_uv(uv, xyz, u, v):
    target = np.array([u, v])
    hit = np.all(uv.min(axis=1) <= target + 1e-9, axis=1) & np.all(uv.max(axis=1) >= target - 1e-9, axis=1)
    for tri, points in zip(uv[hit], xyz[hit], strict=True):
        mat = (tri[1:] - tri[0]).T
        if abs(np.linalg.det(mat)) < 1e-14:
            continue
        ab = np.linalg.solve(mat, target - tri[0])
        if min(ab) >= -1e-8 and ab.sum() <= 1 + 1e-8:
            return points[0] + ab @ (points[1:] - points[0])
    raise ValueError(f'Uncovered shoulder UV at {(u, v)}')


def measure(crown_width_cm, wide):
    with np.load(DONOR/'new-only.npz') as geo:
        groups = geo['groups'][geo['owners'] == 2479]
        uv = geo['uv0'][geo['owners'] == 2479]
        xyz = geo['triangles'][geo['owners'] == 2479]
        rows = []
        for v in np.linspace(.040001, .959999, 161):
            line = []
            along_u=np.array([LOW_U,.151,FOLD_U,.1696,TEST_U,.19,.204,.22] if wide
                             else [LOW_U,.151,FOLD_U,.1696,TEST_U,.19])
            for u in along_u:
                take = groups == ('edge' if u < FOLD_U else 'paint')
                line.append(sample_uv(uv[take], xyz[take], u, v))
            strips = np.linalg.norm(np.diff(line, axis=0), axis=1)
            crown=np.concatenate([[0.],np.cumsum(strips[2:])])
            assert crown_width_cm <= crown[-1], 'Width lies outside the sampled surface'
            high_u=np.interp(crown_width_cm,crown,along_u[2:])
            rows.append([v, high_u, strips[:2].sum()])
        arr = np.array(rows)
        # Verify the interpolated UV mask on interleaved sections on the actual triangles.
        widths=[]
        for v in np.linspace(.041,.959,80):
            hi=np.interp(v, arr[:,0], arr[:,1])
            sample_u=[u for u in along_u if u<hi]+[hi]
            pts=[]
            for u in sample_u:
                take=groups == ('edge' if u<FOLD_U else 'paint')
                pts.append(sample_uv(uv[take],xyz[take],u,v))
            widths.append(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum())
        return arr[:,:2],dict(measuredSections=len(widths), acrossFaceCm=np.round([arr[:,2].min(),arr[:,2].max()],3).tolist(),
                              overCrownTargetCm=crown_width_cm, totalCm=np.round([min(widths),np.median(widths),max(widths)],3).tolist())


def main(wide=False):
    out = HERE / ('graphite-hem-wide' if wide else 'graphite-hem')
    (out/'textures').mkdir(parents=True, exist_ok=True)
    (out/'fbx').mkdir(exist_ok=True)
    stations,audit = measure(3.12 if wide else 1.55, wide)
    observed = paint(out/'textures',stations)
    meshes = {}
    for src in sorted((DONOR/'fbx').glob('*.fbx')):
        dest = out/'fbx'/src.name
        shutil.copyfile(src, dest)
        assert sha(dest) == sha(src)
        meshes[src.name] = sha(dest)
    result = json.loads((DONOR/'geometry.json').read_bytes())
    result['finish'] = dict(source='continuous-flush', swatchSRGB=GRAPHITE.tolist(), roughness=.53,
                            frontLimitU=LOW_U, outerFoldU=FOLD_U,
                            crownLimitURange=[float(stations[:,1].min()), float(stations[:,1].max())],
                            measuredAcrossFold=audit, changedTextures=observed, identicalMeshSHA256=meshes)
    (out/'geometry.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result['finish'], indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wide', action='store_true', help='Widen only the crown side, for a 4.5 cm developed band.')
    main(parser.parse_args().wide)
