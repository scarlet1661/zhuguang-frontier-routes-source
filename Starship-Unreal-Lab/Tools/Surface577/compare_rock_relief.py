"""Depth and neutral-light comparison of two frozen rock meshes at recorded game cameras."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from diagnose import A, E, L, module, read, ref, sha, write

sys.path.insert(0, str(L / 'Tools/Rock568'))
import mesh_delta


# Rectangles in the original 1280 x 720 captures, selected on visible rock.
# The ship, plant, flight marker and the HUD are outside these rectangles.
REGIONS = {
    'near-exterior-after': [(286, 238, 464, 398), (850, 261, 1220, 481)],
    'berth-wide-after': [(738, 90, 810, 174), (852, 94, 953, 183)],
}


def sample_region(mesh, eye, basis, focal, rect, sun):
    x0, y0, x1, y1 = rect
    yy, xx = np.mgrid[y0:y1, x0:x1]
    # Each ray has a forward component of exactly 1. Its parameter is view depth in cm.
    rays = (basis[0] + (xx[..., None] + .5 - 640) / focal * basis[1]
            - (yy[..., None] + .5 - 360) / focal * basis[2])
    depth = np.full(xx.shape, np.inf)
    light = np.zeros_like(depth)
    triangles = mesh['triangles'][:, :, [1, 0, 2]]
    normals = mesh['normals'][:, :, [1, 0, 2]]
    view_space = (triangles - eye) @ basis.T
    for points, norms, view in zip(triangles, normals, view_space):
        z = view[:, 0]
        if z.max() <= 0:
            continue
        left, top, right, bottom = x0, y0, x1, y1
        if z.min() > 0:
            u = 640 + focal * view[:, 1] / z
            v = 360 - focal * view[:, 2] / z
            left, right = max(left, int(np.floor(u.min()))), min(right, int(np.ceil(u.max())))
            top, bottom = max(top, int(np.floor(v.min()))), min(bottom, int(np.ceil(v.max())))
            if left >= right or top >= bottom:
                continue
        sl = np.s_[top-y0:bottom-y0, left-x0:right-x0]
        direction = rays[sl]
        edge1, edge2 = points[1:] - points[0]
        face = np.cross(edge1, edge2)
        denom = direction @ face
        valid = np.abs(denom) > 1e-8
        t = np.divide((points[0] - eye) @ face, denom, where=valid, out=np.zeros_like(denom))
        closer = valid & (t > 0) & (t < depth[sl])
        if not closer.any():
            continue
        rel = (eye - points[0]) + t[..., None] * direction
        norm_sq = face @ face
        u = rel @ np.cross(edge2, face) / norm_sq
        v = rel @ np.cross(face, edge1) / norm_sq
        hit = closer & (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1 + 1e-9)
        if hit.any():
            depth[sl][hit] = t[hit]
            n = norms[0] + u[hit, None] * (norms[1]-norms[0]) + v[hit, None] * (norms[2]-norms[0])
            light[sl][hit] = np.maximum(0, n @ sun / np.linalg.norm(n, axis=1))
    grey = np.where(np.isfinite(depth), 48 + 166 * light, 15).round().astype('uint8')
    return depth, Image.fromarray(grey).convert('RGB')


def main():
    root = A / 'ART-WORLD-14-belt-environment-v1'
    baseline = root / 'candidate-foundation-p0/fbx/SM_W14_MotherRock.fbx'
    candidate = root / 'candidate-surface-p1/fbx/SM_W14_MotherRock.fbx'
    audit = read(E / 'geometry-dbebc1ed/geometry.json')
    assert sha(baseline) == audit['source']['sha256'] and sha(candidate) == audit['candidate']['sha256']
    meshes = [mesh_delta.arrays(mesh_delta.k.read(path)) for path in (baseline, candidate)]
    captures = L / 'Automation/Evidence/RockMaterial578'
    receipt = captures / 'terminal/shipping/720/phase-108.json'
    samples = read(receipt)['presentationMetrics']['samples']
    index = {r['state']: r for r in read(captures / 'originals-for-claude.json')['images'] if r['height'] == 720}
    cameras = module('foundation_views', L / 'Tools/Foundation574/check_views.py')
    sun = np.array(read(E / 'views.json')['sunSite'])
    out = E / 'relief-comparison'
    out.mkdir(exist_ok=True)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
    title = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 24)
    results = []
    for sample in samples:
        state = Path(sample['file']).stem
        if state not in REGIONS:
            continue
        root_pos, root_rot, root_scale = sample['siteRoot'].split('|')
        assert np.allclose(cameras.xyz(root_scale), [1, 1, 1])
        root_basis = cameras.ue_basis(cameras.xyz(root_rot))
        eye = (cameras.xyz(sample['camera']) - cameras.xyz(root_pos)) @ root_basis.T
        assert np.allclose(eye, cameras.xyz(sample['siteCameraCm']), atol=.005, rtol=0)
        basis = cameras.ue_basis(cameras.xyz(sample['rotation'])) @ root_basis.T
        focal = 640 / np.tan(np.deg2rad(sample['fov'] / 2))
        shot = Path(index[state]['path'])
        assert sha(shot) == index[state]['sha256']
        real = Image.open(shot).convert('RGB')
        assert real.size == (1280,720)
        marked = real.copy()
        ink = ImageDraw.Draw(marked)
        board = Image.new('RGB', (1040, 708), '#172028')
        text = ImageDraw.Draw(board)
        caption = '进近' if state.startswith('near') else '泊位回望'
        text.text((18,12), '砾环采掘点  /  ' + caption, font=title)
        text.text((18,55), '普通客户端原图 · MAIN578', font=font)
        text.text((610,55), 'CPU 中性灰局部 · 同一灯向与机位', font=font)
        regions = []
        for i, rect in enumerate(REGIONS[state]):
            answers = [sample_region(mesh, eye, basis, focal, rect, sun) for mesh in meshes]
            old, new = [a[0] for a in answers]
            shared = np.isfinite(old) & np.isfinite(new)
            assert shared.all(), (state, rect, shared.mean())
            delta = np.abs(new-old) / 100
            regions.append(dict(rect=rect, pixels=int(delta.size), depthDeltaP50m=float(np.median(delta)),
                                depthDeltaP95m=float(np.percentile(delta, 95)),
                                depthDeltaMaxM=float(delta.max()), areaBeyond1m=int((delta > 1).sum())))
            color = ('#ffd875','#8adef0')[i]
            ink.rectangle((rect[0],rect[1],rect[2]-1,rect[3]-1), outline=color, width=3)
            ink.text((rect[0]+4, rect[1]+2), str(i+1), fill=color, font=title, stroke_width=1, stroke_fill='black')
            y = 105 + 286*i
            text.text((610,y), f'取样 {i+1}', font=font, fill=color)
            for col, (label, (_, image)) in enumerate(zip(('现装几何','旧分层候选'), answers)):
                x = 610+210*col
                text.text((x,y+32), label, font=font)
                image.thumbnail((194,174),Image.Resampling.LANCZOS)
                board.paste(image, (x,y+67))
            text.text((610,y+244), f'视深差 · 95% 分位  {regions[-1]["depthDeltaP95m"]:.2f} m',font=font)
        marked.thumbnail((572,420),Image.Resampling.LANCZOS)
        board.paste(marked,(18,105))
        text.text((18,450),'仅在标框内对比岩面形体。',font=font)
        text.text((18,483),'右侧采用模型法线与统一灰材，关闭纹理和投影。',font=font)
        file = out / (state+'.png')
        board.save(file)
        results.append(dict(view=state, original=ref(shot), diagram=ref(file), regions=regions))
    assert len(results)==2
    write(out/'results.json',dict(sourceMeshes=[ref(baseline),ref(candidate)], cameraReceipt=ref(receipt),
          coordinates='Site-local UE cm. FBX WORLD axes map y,x,z. Depth along camera forward.',
          limitation='Manually chosen visibly unobstructed rectangles only. CPU depth and neutral imported-normal shading; no current client render, textures, shadows, or whole-route acceptance.',
          views=results))


if __name__ == '__main__':
    main()
