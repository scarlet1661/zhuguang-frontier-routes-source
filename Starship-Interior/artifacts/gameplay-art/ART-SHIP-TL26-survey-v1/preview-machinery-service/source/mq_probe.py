# TL26 machinery service study (Claude): what is in the machinery room now. Lists every piece whose bounds touch the room (x -410..-190, crew hull), with part,
# zone, faces and bounds; then rasters candidate player cameras (cf_ras) and prints the pixel share of every piece seen (door station / inside station).
# Usage: python -B mq_probe.py <pieces.npz> <out prefix> <cams json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
from PIL import Image
P, OUT = sys.argv[1:3]
D = np.load(P); n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str)
lo = np.array([-410.0, -480.0, -5.0]); hi = np.array([-190.0, -60.0, 300.0])
rows = {}
for i in range(len(n)):
    F = pts[off[i]:off[i + 1]]
    if (F.max(0) >= lo).all() and (F.min(0) <= hi).all():
        k = part[i] + '/' + piece[i]; r = rows.setdefault(k, [0, set(), F.min(0).copy(), F.max(0).copy()]); r[0] += 1; r[1].add(zone[i]); r[2] = np.minimum(r[2], F.min(0)); r[3] = np.maximum(r[3], F.max(0))
for k in sorted(rows):
    r = rows[k]
    if r[0] > 400: continue
    print('%-48s faces %4d zone %-22s x %7.1f..%7.1f y %7.1f..%7.1f z %6.1f..%6.1f' % (k, r[0], ','.join(sorted(r[1])), r[2][0], r[3][0], r[2][1], r[3][1], r[2][2], r[3][2]))
for k in sorted(rows):
    r = rows[k]
    if r[0] > 400: print('%-48s faces %4d (large piece, bounds x %.0f..%.0f)' % (k, r[0], r[2][0], r[3][0]))
# the two machine boxes face by face
for nm in ('machine_port', 'machine_starboard', 'machinery_end_wall'):
    I = np.flatnonzero(piece == nm)
    print('\n%s faces %d part %s' % (nm, len(I), ','.join(sorted(set(part[I])))))
    for i in I[:12]:
        F = pts[off[i]:off[i + 1]]; N = sum(np.cross(F[k], F[(k + 1) % len(F)]) for k in range(len(F))); a = np.linalg.norm(N) / 2; N = N / (2 * a)
        print('   zone %-12s n (%.2f %.2f %.2f) ' % (zone[i], *N) + ' '.join('(%.1f,%.1f,%.1f)' % tuple(p) for p in F))
if len(sys.argv) > 3:
    CAMS = json.load(open(sys.argv[3], encoding='utf-8'))
    for c in CAMS:
        r = raster(P, c['eye'], c['target'], c['hfov'], 640, 360, hide=tuple(c.get('hide', ())), xf=c.get('xf')); FB = r['FB']; vis = FB >= 0; pc = r['piece']; pt = r['part']
        key = np.where(vis, pc[np.maximum(FB, 0)], ''); cnt = {}
        for k in np.unique(key[vis]): cnt[k] = int((key == k).sum())
        tot = 640 * 360; top = sorted(cnt.items(), key=lambda kv: -kv[1])[:18]
        print('\n', c['name'], c['eye'], c['target'], c['hfov'], ' '.join('%s %.1f%%' % (k, 100 * v / tot) for k, v in top))
        for nm in ('machine_port', 'machine_starboard', 'machinery_end_wall', 'leaf'):
            m = key == nm; ys, xs = np.nonzero(m)
            if len(xs): print('    %s px %.1f%% bbox x %d..%d y %d..%d (of 640 x 360)' % (nm, 100 * m.sum() / tot, xs.min(), xs.max(), ys.min(), ys.max()))
        nn, oo, Pp = r['n'], r['off'], r['P']; NF = np.zeros((len(nn), 3))
        for f in np.unique(FB[vis]):
            V = Pp[oo[f]:oo[f + 1]]; v = sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V))); NF[f] = v / max(np.linalg.norm(v), 1e-12)
        Ld = np.array([0.5, -0.4, 0.75]); Ld /= np.linalg.norm(Ld); sh = np.where(vis, 40 + 190 * np.abs(NF[np.maximum(FB, 0)] @ Ld), 10.0)
        for nm, add in (('machine_port', 50), ('machine_starboard', 25), ('machinery_end_wall', -20)): sh = np.where(key == nm, np.clip(sh + add, 0, 255), sh)
        Image.fromarray(np.clip(np.repeat(sh[..., None], 3, -1), 0, 255).astype(np.uint8)).save('%s_%s.png' % (OUT, c['name']))
