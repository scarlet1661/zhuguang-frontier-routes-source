# MAIN713 C02 shoulder (Claude): face frame of the bright face (P2 tris 5,6,7,8): outward normal, in-plane view / light directions, screen directions.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(os.path.dirname(HERE), 'r5', 'survey.json'), encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; BAS = np.array(cam['basis'])
SD = np.array(S['light']['towardsLightUe']); SD /= np.linalg.norm(SD)
z = np.load(os.path.join(HERE, 'c02_p2_site.npz')); V, F = z['V'], z['F']
fn = -np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = .5 * np.linalg.norm(fn, axis=1); fn /= (2 * ar)[:, None]   # outward (site winding is inward)
f = 640 / np.tan(np.radians(cam['fov'] / 2))
def proj(P): c = (np.asarray(P) - E) @ BAS.T; return np.stack([640 + f * c[..., 1] / c[..., 0], 360 - f * c[..., 2] / c[..., 0]], -1)
seed = [8, 6, 7]
n = (fn[seed] * ar[seed, None]).sum(0); n /= np.linalg.norm(n)
vs = np.unique(F[[5, 6, 7, 8]]); h = V[vs] @ n; print('vertex heights rel max (m):', dict(zip(vs.tolist(), np.round(h - h.max(), 2).tolist())))
for i in [5, 6, 7, 8]: print('tri', i, 'angle to n %.1f deg' % np.degrees(np.arccos(np.clip(fn[i] @ n, -1, 1))))
C = V[F[seed]].reshape(-1, 3).mean(0); v = E - C; dist = np.linalg.norm(v); v /= dist
vt = v - n * (v @ n); st = SD - n * (SD @ n)
print('n', n.round(4), 'n.v %.3f n.s %.3f dist %.0f m  m/px %.2f' % (n @ v, n @ SD, dist, dist / f))
print('|vt| %.3f |st| %.3f angle(vt,st) %.1f deg' % (np.linalg.norm(vt), np.linalg.norm(st), np.degrees(np.arccos(vt @ st / np.linalg.norm(vt) / np.linalg.norm(st)))))
p0 = proj(C)
for name, d in (('vt', vt / np.linalg.norm(vt)), ('st', st / np.linalg.norm(st)), ('n', n)):
    p1 = proj(C + d * 20); print(name, 'screen dir (20 m):', (p1 - p0).round(2))
# in-plane screen axes: which world in-plane direction maps to screen +x / +y
for ang in range(0, 360, 30):
    a = np.radians(ang); e1 = vt / np.linalg.norm(vt); e2 = np.cross(n, e1); d = np.cos(a) * e1 + np.sin(a) * e2
    print('ang %3d' % ang, 'scr', (proj(C + d * 20) - p0).round(2), 'd.v %.3f d.s %.3f' % (d @ v, d @ SD))
json.dump(dict(n=n.tolist(), h0=float(h.max()), C=C.tolist(), e1=(vt / np.linalg.norm(vt)).tolist(), e2=np.cross(n, vt / np.linalg.norm(vt)).tolist(), v=v.tolist(), s=SD.tolist()),
          open(os.path.join(HERE, 'frame.json'), 'w'), indent=1)
