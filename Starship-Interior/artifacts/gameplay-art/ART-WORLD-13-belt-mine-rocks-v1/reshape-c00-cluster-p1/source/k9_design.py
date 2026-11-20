# ART-WORLD-13 reshape-c00-cluster-p1 (Claude): turn a screen-space block spec into site-frame points. A block point is [x, y, off] at the
# MAIN713 approach-far 720p camera: the pixel ray hits the reference instance's installed surface at camera depth z (nearest pixel of that
# instance in the installed render), and the point sits `off` metres further along the ray (negative = towards the camera). Blocks keep the
# real depth of their instance; the row transform never changes.
# Usage: python k9_design.py <survey.json> <before_buf.npz> <spec.json> <out blocks3d.json>
import sys, json
sys.dont_write_bytecode = True
import numpy as np
SVJ, BUF, SPEC, OUT = sys.argv[1:5]
S = json.load(open(SVJ, encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; FW, RT, UP = [np.array(v) for v in cam['basis']]
f = 640 / np.tan(np.radians(cam['fov'] / 2))
b = np.load(BUF); names = json.loads(str(b['names'])); oid = b['oid']; dep = b['depth']          # 2x supersampled
P = json.load(open(SPEC, encoding='utf-8'))
def ray(x, y): return FW + RT * ((x - 640) / f) - UP * ((y - 360) / f)
cache = {}
def zref(inst, x, y):
    k = names.index(inst)
    if k not in cache: cache[k] = np.argwhere(oid == k)
    pts = cache[k]; j = np.argmin(((pts[:, 0] + .5) / 2 - y) ** 2 + ((pts[:, 1] + .5) / 2 - x) ** 2); yy, xx = pts[j]
    return float(dep[yy, xx]), float(np.hypot((xx + .5) / 2 - x, (yy + .5) / 2 - y))
out = {}
for iid, spec in P['instances'].items():
    blocks = []
    for bl in spec.get('blocks', []):
        if 'plane' in bl:   # resolved in Blender: outline rays onto a cut plane of this instance, thickened inwards
            blocks.append(dict(name=bl.get('name', ''), plane=bl['plane'], outline=bl['outline'], thick=bl['thick'], rays=[ray(x, y).tolist() for x, y in bl['outline']])); continue
        ref = bl.get('ref', iid); pts = []; far = 0.0; anc = bl.get('anchor')
        za = zref(ref, *anc)[0] if anc else None
        for x, y, off in bl['points']:
            z, dpx = (za, 0.0) if anc else zref(ref, x, y); r = ray(x, y); far = max(far, dpx)
            pts.append((E + r * z + r / np.linalg.norm(r) * off).tolist())
        blocks.append(dict(name=bl.get('name', ''), points=pts, refInstance=ref, anchor=anc, maxPxToRefSurface=round(far, 1), mode=bl.get('mode', 'add')))
    out[iid] = dict(base=spec.get('base', 'installed'), precuts=spec.get('precuts', []), blocks=blocks, postcuts=spec.get('postcuts', []), role=spec.get('role', ''))
json.dump(out, open(OUT, 'w', encoding='utf-8'), indent=1)
print({k: (v['base'], len(v['precuts']), len(v['blocks']), len(v['postcuts'])) for k, v in out.items()})
