# ZG-K01-FIRSTHAUL-UPLINK-10 (unchanged from UPLINK-07): measures the P1 originals this dress sits on, straight from the staging-p1 OBJ files
# (site metres, g = element).  Run:  python -B -X utf8 uplink_survey.py   -> ../survey.json
# Output is in relay centimetres, UE(x,y,z) = site(y,x,z) * 100, the frame relay_work.inl is written in.
import glob, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
OBJ = os.path.abspath(os.path.join(OUT, '..', '..', 'ART-WORLD-02-near-stations-v1', 'staging-p1', 'obj'))
PIECES = ('ServiceModule', 'ServiceTrusses', 'RadiatorFan', 'ApproachCrown', 'ApproachCrownSupport_Left', 'ApproachCrownSupport_Right',
          'Mast_C1', 'Mast_C2')


def groups(path):
    V = []; G = {}; cur = None
    for line in open(path, encoding='utf-8'):
        if line.startswith('v '):
            V.append([float(q) for q in line.split()[1:4]])
        elif line.startswith('g '):
            cur = line.split(None, 1)[1].strip()
        elif line.startswith('f ') and cur is not None:
            G.setdefault(cur, set()).update(int(t.split('/')[0]) - 1 for t in line.split()[1:])
    V = np.array(V)
    return {k: V[sorted(i)] for k, i in G.items()}


def ue(P):
    return np.stack([P[:, 1], P[:, 0], P[:, 2]], 1) * 100.


def main():
    res = {}
    for piece in PIECES:
        path = os.path.join(OBJ, 'SM_W02_Relay_%s_LOD0.obj' % piece)
        if not os.path.exists(path):
            res[piece] = 'missing: ' + path; continue
        for name, P in groups(path).items():
            Q = ue(P); res['%s/%s' % (piece, name)] = {'min': np.round(Q.min(0), 1).tolist(), 'max': np.round(Q.max(0), 1).tolist(), 'vertices': int(len(Q))}
    # the red tank: axis along relay Y through (-9500, *, 4000); radius of every vertex about that axis, by station along it
    T = ue(groups(os.path.join(OBJ, 'SM_W02_Relay_ServiceModule_LOD0.obj'))['tank_port'])
    r = np.hypot(T[:, 0] + 9500., T[:, 2] - 4000.); prof = {}
    for y, q in zip(np.round(T[:, 1], 1), np.round(r, 1)):
        prof.setdefault(float(y), set()).add(float(q))
    res['tank_port profile: station y -> radii about the axis'] = {('%.1f' % k): sorted(v) for k, v in sorted(prof.items())}
    # one radiator blade: local frame of the blade (span from the mast axis, up from the blade centre, across)
    F = groups(os.path.join(OBJ, 'SM_W02_Relay_RadiatorFan_LOD0.obj'))
    for n in (0, 1):
        A = .2 + np.pi * .25 * n; span = np.array([np.sin(A), np.cos(A), 0.]); t = np.array([np.cos(A), -np.sin(A), 0.])
        Q = ue(F['panel_%d' % n]) - np.array([1500., 17000., 7200. + 1000. * (n % 2)])
        L = np.stack([Q @ span, Q[:, 2], Q @ t], 1)
        res['RadiatorFan/panel_%d in its own frame (span, up, across)' % n] = {'min': np.round(L.min(0), 1).tolist(), 'max': np.round(L.max(0), 1).tolist()}
    with open(os.path.join(OUT, 'survey.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'source': 'ART-WORLD-02-near-stations-v1/staging-p1/obj, LOD0, read only', 'frame': 'relay cm, UE(x,y,z)=site(y,x,z)*100', 'elements': res},
                  fh, ensure_ascii=False, indent=1)
    for k, v in res.items():
        print(k, json.dumps(v))
    return 0


if __name__ == '__main__':
    sys.exit(main())
