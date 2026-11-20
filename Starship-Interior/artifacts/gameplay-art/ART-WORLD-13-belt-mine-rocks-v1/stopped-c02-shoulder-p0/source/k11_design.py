# MAIN713 C02 shoulder (Claude): screen-drawn shoulders of the C02 bright face -> subtract hulls (k9_build_bl blocks3d format).
# Each shoulder is a recess under the face reference plane (outward n, height h0 = highest vertex of P2 tris 6/7/8):
#   near edge A1-A2 (depth hA1/hA2 under the plane), far edge B1-B2 on the face crease (depth 0), floor = plane through A1', A2', B1', B2' (least squares).
#   Hull = footprint lifted +LIFT m above the plane  U  floor points. Risers / ends are perpendicular to the face (contain n).
# Usage: python k11_design.py <spec.json> <out blocks3d.json>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(os.path.dirname(HERE), 'r5', 'survey.json'), encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; FW, RT, UP = [np.array(v) for v in cam['basis']]
FR = json.load(open(os.path.join(HERE, 'frame.json'))); n = np.array(FR['n']); h0 = FR['h0']; SD = np.array(FR['s']); e1 = np.array(FR['e1']); e2 = np.array(FR['e2'])
f = 640 / np.tan(np.radians(cam['fov'] / 2)); LIFT = 4.0
SP = json.load(open(sys.argv[1], encoding='utf-8'))
def onplane(x, y, h=0.0):
    r = FW + RT * ((x - 640) / f) - UP * ((y - 360) / f); t = (h0 - h - E @ n) / (r @ n); return E + r * t
blocks = []; rep = []
floors = {}
for sh in SP['shoulders']:
    A1, A2, B2, B1 = [np.array(p, float) for p in (sh['A1'], sh['A2'], sh['B2'], sh['B1'])]
    foot = [onplane(*p) for p in (A1, A2, B2, B1)]
    if 'onFloorOf' in sh:      # nested: near-edge depth = parent floor depth + extra
        pn, pc = floors[sh['onFloorOf']]
        dep = lambda P: (P @ n - (h0 - 0)) * -1          # depth of plane point P under h0 plane (0 here)
        def parent_depth(P):     # depth under the ref plane of the parent floor along n at footprint point P
            t = (pc - P) @ pn / (n @ pn); return -t        # P + n t lies on the parent floor -> depth = -t
        dA = [parent_depth(foot[0]) + sh['extra'][0], parent_depth(foot[1]) + sh['extra'][1]]
    else: dA = sh['depth']
    fl = [foot[0] - n * dA[0], foot[1] - n * dA[1], foot[2] - n * sh.get('farDepth', 0.0), foot[3] - n * sh.get('farDepth', 0.0)]
    Q = np.array(fl); c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c); fnrm = vt[2] * np.sign(vt[2] @ n); res = float(np.abs((Q - c) @ fnrm).max())
    Q = Q - np.outer((Q - c) @ fnrm, fnrm)          # project floor points onto their plane (coplanar hull bottom)
    floors[sh['name']] = (fnrm, c)
    top = [p + n * LIFT for p in foot]
    blocks.append(dict(name=sh['name'], points=[p.tolist() for p in top] + [p.tolist() for p in Q], mode='subtract', refInstance='C02', anchor=None, maxPxToRefSurface=0.0))
    # face report: floor and walls (rock-outward normals), visibility / light
    cen = np.mean(foot, 0); v = E - cen; v /= np.linalg.norm(v)
    walls = {}
    for nm, (i, j) in dict(riser=(0, 1), endA=(3, 0), endB=(1, 2)).items():
        d = foot[j] - foot[i]; w = np.cross(n, d); w /= np.linalg.norm(w)
        if w @ (np.mean(foot, 0) - foot[i]) < 0: w = -w          # rock wall normal points into the recess
        walls[nm] = dict(nv=round(float(w @ v), 3), ns=round(float(w @ SD), 3))
    tilt = float(np.degrees(np.arccos(np.clip(fnrm @ n, -1, 1))))
    widthM = float(np.linalg.norm(np.cross(foot[3] - foot[2], foot[0] - foot[2])) / np.linalg.norm(foot[3] - foot[2]))
    rep.append(dict(name=sh['name'], nearDepthM=[round(float(x), 2) for x in dA], floorTiltDeg=round(tilt, 1), floorNs=round(float(fnrm @ SD), 3), floorNv=round(float(fnrm @ v), 3),
                    faceNs=round(float(n @ SD), 3), coplanarResidualM=round(res, 3), nearEdgeLenM=round(float(np.linalg.norm(foot[1] - foot[0])), 1), widthAtA1M=round(widthM, 1),
                    walls=walls, hiddenFloorStretchM=round(float(np.mean(dA)) * abs(float(v @ np.cross(n, (foot[1] - foot[0]) / np.linalg.norm(foot[1] - foot[0])))) / max(float(fnrm @ v), 1e-6), 1)))
    print(json.dumps(rep[-1]))
json.dump({'C02': dict(base=os.path.join(HERE, 'c02_p2_site.npz'), precuts=[], blocks=blocks, postcuts=[], role='C02 bright-face shoulders (MAIN713)')}, open(sys.argv[2], 'w', encoding='utf-8'), indent=1)
json.dump(rep, open(os.path.splitext(sys.argv[2])[0] + '_report.json', 'w'), indent=1)
