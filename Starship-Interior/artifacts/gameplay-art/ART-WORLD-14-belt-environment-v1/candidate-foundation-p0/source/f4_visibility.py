# ART-WORLD-14 candidate-foundation-p0 (Claude, MAIN574): how much of the mother rock each native camera actually shows.
# For each rendered native view: the rock's unoccluded screen silhouette (every triangle projected with the same eye / forward / up / FOV as f4_render.py,
# near-plane clipped, rasterised at 1280 x 720), the pixels that changed between the before / after frames (max channel difference > 6 / 255), and
# the share of the silhouette that is actually visible. The reference ship box silhouette is reported too, so occlusion by the ship is explicit.
# Usage: python f4_visibility.py <f4 build dir> <views dir> <m1 dir> <out json>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw
LD, VD, M1, OUTJ = sys.argv[1:5]; W, H = 1280, 720; Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True)
FR = json.load(open(os.path.join(LD, 'ship-frame.json'), encoding='utf-8')); ROCK = np.load(os.path.join(LD, 'candidate-render.npz'))
SCN = json.load(open(os.path.join(VD, 'render-report.json'), encoding='utf-8'))
def sil(tris, cv):
    e, f, u = (np.array(cv[k], float) for k in ('eyeUeCm', 'forward', 'up')); r = np.cross(u, f); k = (W / 2) / math.tan(math.radians(cv['fovH']) / 2)
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    for t in tris:
        c = np.stack([(t - e) @ r, (t - e) @ u, (t - e) @ f], 1); poly = []
        for i in range(3):                                            # clip to z >= 10 cm
            a, b = c[i], c[(i + 1) % 3]
            if a[2] >= 10: poly.append(a)
            if (a[2] >= 10) != (b[2] >= 10): s = (10 - a[2]) / (b[2] - a[2]); poly.append(a + s * (b - a))
        if len(poly) >= 3: dr.polygon([(W / 2 + p[0] / p[2] * k, H / 2 - p[1] / p[2] * k) for p in poly], fill=255)
    return np.array(im) > 0
out = {}
for vid, cv in SCN['views'].items():
    b = np.asarray(Image.open(os.path.join(VD, 'F4M_%s_before.png' % vid)).convert('RGB'), np.int16); a = np.asarray(Image.open(os.path.join(VD, 'F4M_%s_after.png' % vid)).convert('RGB'), np.int16)
    ch = np.abs(a - b).max(2) > 6; rs = sil(ROCK['tris'], cv)
    ship = Z['b_tris'][Z['b_inst'] == 'REF_Ship']; ship = ship if cv.get('shipSiteCm') is None else ship @ np.array(FR['worldToSite']).T + np.array(cv['shipSiteCm']); box = sil(ship, cv)
    vis = ch & rs
    out[vid] = {'rockSilhouettePx': int(rs.sum()), 'rockSilhouetteShare': round(float(rs.mean()), 4), 'changedPx': int(ch.sum()), 'changedShare': round(float(ch.mean()), 4),
                'visibleRockPx': int(vis.sum()), 'visibleShareOfSilhouette': round(float(vis.sum() / max(1, rs.sum())), 3),
                'shipBoxOverRockPx': int((box & rs).sum()), 'changedOutsideSilhouettePx': int((ch & ~rs).sum())}
    Image.fromarray(np.where(rs[..., None], np.where(vis[..., None], [255, 200, 60], [90, 90, 200]), [0, 0, 0]).astype(np.uint8)).save(os.path.join(os.path.dirname(OUTJ), 'F4V_%s_mask.png' % vid))
json.dump({'rule': 'silhouette = unoccluded projected rock (same camera basis); visible = silhouette AND before/after max-channel diff > 6; mask: orange visible, blue hidden', 'views': out},
          open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1)
print(json.dumps(out, indent=1))
