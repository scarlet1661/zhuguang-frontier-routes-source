# ART-GP-010-P0 collision fix (Claude): clearance of the collision SHAPES (not the render meshes) over the P0 motion samples, with the same
# exact method and adaptive continuous bounds as k01d_motion.py (aim grid 5 deg, 27 stow paths x 101, stop / reverse demo). The motion module is
# reused unchanged; only the per-part triangles it reads are swapped for the shape meshes, and the plane separations are recomputed for the
# shapes (y slabs for arm / carrier / barrels, z plane for the yaw bearing, swept x / z for arm vs drum / rest).
# Usage: python k01d_colmotion.py <source dir> <work dir> <p0 package dir> --site T1|T2      then      ... --merge
import sys, os, json, math, itertools
import numpy as np
SRC, WORK, P0D = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
sys.argv = [sys.argv[0], SRC, WORK] + sys.argv[4:]                       # k01d_motion reads <source> <work>
import k01d_motion as Mo, k01d_design as D, k01d_hull as H
UE = np.array([1.0, -1.0, 1.0])
COL = json.load(open(os.path.join(WORK, 'data', 'collision-proposal.json'), encoding='utf-8'))


def shape_meshes(key):
    out = {pid: [] for pid in D.ORDER}; verts = {pid: [] for pid in D.ORDER}
    for s in COL['shapes']:
        if s.get('site') not in (None, key):
            continue
        if s['shape'] == 'box':
            c, h = np.array(s['centreCm']) * UE, np.array(s['halfExtentCm'])
            P_ = np.array([c + h * [i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
        else:
            P_ = np.array(s['verticesCm']) * UE
        _, F, N, Dd = H.hull(P_); out[s['owner']].append(P_[F]); verts[s['owner']].append((s['id'], P_))
    return {pid: np.vstack(v) for pid, v in out.items()}, verts


def separation_shapes(verts):
    def yabs(pid, f=min):
        return f(f(np.abs(P_[:, 1])) for _, P_ in verts[pid])
    out = {}
    base_top = max(P_[:, 2].max() for _, P_ in verts['base']); yaw_bot = D.OFFSET['yaw'][2] + min(P_[:, 2].min() for _, P_ in verts['yaw'])
    out['base|yaw'] = {'plane': 'z (site frame)', 'gapCm': round(yaw_bot - base_top, 4), 'why': 'yaw rotates about Z'}
    out['arm|carrier'] = {'plane': 'y slab', 'gapCm': round(yabs('arm') - yabs('carrier', max), 4), 'why': 'arm and pitch rotate about Y'}
    out['arm|barrels'] = {'plane': 'y slab', 'gapCm': round(yabs('arm') - yabs('barrels', max), 4), 'why': 'as arm|carrier'}
    A = np.vstack([P_ for _, P_ in verts['arm']]); r = np.linalg.norm(A, axis=1).max(); step = math.radians(0.01); hz = D.OFFSET['arm'][2]
    zmin, xmax = 1e9, -1e9
    for a in np.arange(0.0, 90.0 + 1e-9, 0.01):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        zmin = min(zmin, (A[:, 0] * s + A[:, 2] * c).min()); xmax = max(xmax, (A[:, 0] * c - A[:, 2] * s).max())
    zmin -= r * step / 2; xmax += r * step / 2
    gaps = {}
    for sid, P_ in verts['yaw']:
        g = []
        if np.abs(P_[:, 1]).min() >= 0 and (P_[:, 1].min() > 0 or P_[:, 1].max() < 0):
            g.append(np.abs(P_[:, 1]).min() - yabs('arm', max))           # bracket outside the arm slab
        g.append(zmin + hz - P_[:, 2].max()); g.append(P_[:, 0].min() - xmax)
        gaps[sid] = round(max(g), 4)
    out['yaw|arm'] = {'plane': 'per yaw shape: y slab, swept z or swept x', 'gapCm': min(gaps.values()), 'detail': gaps,
                      'why': 'arm rotates about Y through the hinge; x / z extremes swept over 0..90 deg at 0.01 deg with margin'}
    return out


if __name__ == '__main__' and '--site' in sys.argv:
    key = sys.argv[sys.argv.index('--site') + 1]
    Mo.SR = json.load(open(os.path.join(P0D, 'data', 'build-report.json'), encoding='utf-8'))['demoFrames']['S']
    L, V = shape_meshes(key)
    Mo.local_tris = lambda k: (L, V)
    Mo.separation = separation_shapes
    res = Mo.run_site(key)
    json.dump(res, open(os.path.join(WORK, 'data', 'colmotion-%s.json' % key), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('K01D_COLMOTION_SITE_OK', key, flush=True)
elif __name__ == '__main__' and '--merge' in sys.argv:
    out = {'schema': 'k01def-collision-clearance/1', 'what': 'collision proposal shapes (not render meshes) over the P0 motion samples',
           'method': 'k01d_motion.py unchanged: exact SAT + triangle distance per sample, continuous bounds with adaptive subdivision; part pairs relative; '
                     'plane separations recomputed for the shapes', 'dmaxCm': Mo.DMAX, 'sites': {}}
    import hashlib
    out['proposalSha256'] = hashlib.sha256(open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'rb').read()).hexdigest()
    for key in ('T1', 'T2'):
        out['sites'][key] = json.load(open(os.path.join(WORK, 'data', 'colmotion-%s.json' % key), encoding='utf-8'))
    json.dump(out, open(os.path.join(WORK, 'reports', 'collision-clearance.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('K01D_COLMOTION_OK', flush=True)
