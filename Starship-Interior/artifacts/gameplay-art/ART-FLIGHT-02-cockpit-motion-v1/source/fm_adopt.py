# ART-FLIGHT-02 (Claude, MAIN289 follow-up): one-time adoption of the objects-pass frames rendered before fm_frameplan fingerprints existed.
# A legacy frame (no fingerprint) is stamped with the fingerprint of the current plan only when the inputs it was rendered from are the
# current ones up to a stated equivalence; every other legacy frame is left unstamped, so fm_chase_bl.py renders it again.
#   poses    the frame's ship pose, eye and chase camera in the track / chase files the legacy runs used (--old-track / --old-chase) equal
#            the current ones (the MAIN288 manual brake changed the track from k 3300 on: those frames are never adopted)
#   cockpit, cockpit-lane   K-01 hidden; the current recipe only adds the window-box render border, outside of which the composite shows
#            the MAIN275 plate anyway -> equivalent
#   chase    frames rendered before the stowed-parts fix carry the stairs / gear / lift: equivalent only where fm_stowcheck_bl.py finds
#            none of those parts in view (--stowcheck); the low-camera stretch k 2390 - 2729 was already re-rendered stowed
#   chase-lane  the K-01 holdout carried the stowed parts too: equivalent where they are not in view, or where no drawn lane buoy
#            projects inside the screen box of the stowed parts (+ 12 px)
# A first pass (2026-11-01) used "camera >= 10 m above the ship" instead of the stowcheck; the resume test disproved it (k 2730: the side
# door stairs in view), so frames stamped by that rule are re-checked and withdrawn (deleted, to be rendered again) when they fail.
# Writes the stamp (fingerprint, plan, adoptedRule) into the frame file (temp + rename) and a summary json outside the package.
# Usage: python fm_adopt.py <source dir> <游戏 root> <work dir> --old-track <json> --old-chase <json> --stowcheck <json> --report <json> [--dry]
import sys, os, json, argparse
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('root'); ap.add_argument('work'); ap.add_argument('--old-track', required=True); ap.add_argument('--old-chase', required=True)
ap.add_argument('--stowcheck', required=True); ap.add_argument('--report', required=True); ap.add_argument('--dry', action='store_true'); A = ap.parse_args()
STOWPX = {int(k): v for k, v in json.load(open(A.stowcheck, encoding='utf-8')).items()}
Z_RULE = 'camera >= 10 m above the ship: stowed parts behind the hull'
sys.path.insert(0, A.src); sys.dont_write_bytecode = True
import fm_frameplan as FP
import fm_lane
P = json.load(open(os.path.join(A.src, 'fm_params.json'), encoding='utf-8')); TR = json.load(open(os.path.join(A.work, 'data', 'track.json'), encoding='utf-8'))
CA = json.load(open(os.path.join(A.work, 'data', 'chase.json'), encoding='utf-8'))['frames']
OT = json.load(open(A.old_track, encoding='utf-8'))['frames']; OC = json.load(open(A.old_chase, encoding='utf-8'))['frames']
DF = {k: np.array(v) for k, v in TR['destinationFrame'].items()}; LANE = [p['pos'] for p in fm_lane.lane_points(P['proposal']['approachLane'], DF)]
PL = FP.Planner(P, TR, CA, A.root, A.work, LANE)
Z = np.load(FP.asset_paths(A.root)['ship']); cats = [str(c) for c in Z['cats']]
STOW = Z['tris'][np.isin(Z['cat'], [cats.index(c) for c in P['chase']['hiddenShipCategories']])].reshape(-1, 3) / 100.0     # B frame m: x fwd, y left, z up
STOW = STOW[::7]


def same_pose(view, k):
    if k >= len(OT):
        return False
    a, b = OT[k], TR['frames'][k]
    if a['ship'] != b['ship'] or a['eye'] != b['eye']:
        return False
    return view.split('-')[0] != 'chase' or OC.get(str(k)) == CA.get(str(k))


def lane_clear_of_stowed(k, spec):
    """no drawn lane buoy projects inside the screen box of the stowed parts (+12 px) in the chase camera of frame k"""
    fr = TR['frames'][k]; c = CA[str(k)]; f, u = np.array(fr['ship']['forward']), np.array(fr['ship']['up']); r = np.cross(f, u); pos = np.array(fr['ship']['position'])
    eye, cf, cu = np.array(c['eye']), np.array(c['forward']), np.array(c['up']); cr = np.cross(cf, cu); fpx = 480. / np.tan(np.radians(P['chase']['fovDeg'] / 2))
    world = pos + STOW[:, 0:1] * f - STOW[:, 1:2] * r + STOW[:, 2:3] * u; d = world - eye; z = d @ cf
    if not (z > 0.5).any():
        return True
    d, z = d[z > 0.5], z[z > 0.5]; x = 480 + fpx * (d @ cr) / z; y = 270 - fpx * (d @ cu) / z; box = (x.min() - 12, x.max() + 12, y.min() - 12, y.max() + 12)
    for i, *rel in (spec['buoys'] or {'drawn': []})['drawn']:
        q = pos + np.array(rel) - eye; zq = q @ cf
        if zq > 0.5:
            xq, yq = 480 + fpx * (q @ cr) / zq, 270 - fpx * (q @ cu) / zq
            if box[0] <= xq <= box[1] and box[2] <= yq <= box[3]:
                return False
    return True


summary = {}
for view in ('chase', 'cockpit', 'chase-lane', 'cockpit-lane'):
    d = os.path.join(A.work, 'objects', view); s = {'legacy': 0, 'adopted': {}, 'notAdopted': {}, 'withdrawn': 0}
    if not os.path.isdir(d):
        continue
    for fn in sorted(os.listdir(d)):
        if not (fn.startswith('k') and fn.endswith('.npz')):
            continue
        k = int(fn[1:6]); path = os.path.join(d, fn)
        with np.load(path) as z_:
            recheck = 'adoptedRule' in z_.files and str(z_['adoptedRule']) == Z_RULE
            if 'fingerprint' in z_.files and not recheck:
                continue
            data = {n: z_[n] for n in ('rgba', 'depth')}
        s['legacy'] += 1; spec = PL.plan(view, k); rule = None; why = None
        if not same_pose(view, k):
            why = 'pose changed (track / chase camera)'
        elif not spec['needed']:
            why = 'no longer needed by the plan'
        elif view in ('cockpit', 'cockpit-lane'):
            rule = 'K-01 hidden; window-box border only'
        elif view == 'chase' and 2390 <= k <= 2729:
            rule = 'rendered with the stowed parts (low-camera stretch re-render)'
        elif STOWPX.get(k, 1) == 0:
            rule = 'stowed parts not in view (stowcheck)'
        elif view == 'chase-lane' and lane_clear_of_stowed(k, spec):
            rule = 'no lane buoy inside the screen box of the stowed parts'
        else:
            why = 'stowed parts in view: rendered with deployed stairs / gear / lift' if view == 'chase' else 'stowed parts in view near a lane buoy'
        if rule:
            s['adopted'][rule] = s['adopted'].get(rule, 0) + 1
            if not A.dry:
                tmp = os.path.join(d, '_k%05d.partial.npz' % k)
                np.savez_compressed(tmp, **data, fingerprint=np.array(FP.fingerprint(spec)), plan=np.array(json.dumps(spec)), adoptedRule=np.array(rule))
                os.replace(tmp, path)
        else:
            s['notAdopted'][why] = s['notAdopted'].get(why, 0) + 1
            if recheck:
                s['withdrawn'] += 1
                if not A.dry:
                    os.remove(path)
    summary[view] = s; print('FM_ADOPT', view, json.dumps(s, ensure_ascii=False), flush=True)
json.dump({'dry': A.dry, 'views': summary}, open(A.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
