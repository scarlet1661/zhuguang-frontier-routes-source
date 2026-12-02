# TL26 import prep (Claude, read only): for each acceptance camera, what the client base frame shows that differs from the state after this import.
# States are built from the real FBX files of engineering's selections (static authored poses, as the cameras use no transforms):
#   final = TL26HelmSeatB7R1 "after" with SM_TL26_Interior_Sample = candidate-prep-wash-drain-a (optionally plus the pending B9 cores / B8 seat);
#   base  = the selection of the capture set the base frame comes from.
# A 96 x 54 ray grid per camera; a ray counts as changed when its first-hit polygon (corner positions) is not in the other state.
# Usage: python -B r1_views.py <out json>
import sys, os, json, collections
import numpy as np
sys.dont_write_bytecode = True
import b2_kit as B
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'; j = os.path.join
sel = lambda d: json.load(open(j(EV, d, 'selection.json'), encoding='utf-8'))['after']
pk = lambda P: tuple(sorted(map(tuple, np.round(np.asarray(P), 3) + 0.0)))
cache = {}
def load(f):
    if f not in cache:
        polys, _, _ = B.read_fbx(j(ART, *f.split('/'))); cache[f] = [p[:, :3] * [1, -1, 1] for p in polys]     # ship frame
    return cache[f]
def state(files):
    T, own, keys = [], [], {}
    for part, f in sorted(files.items()):
        ks = set()
        for p in load(f):
            k = pk(p); ks.add(k)
            for i in range(1, len(p) - 1): T.append([p[0], p[i], p[i + 1]]); own.append((part, k))
        keys[part] = ks
    return np.array(T), own, keys
WASH = 'candidate-prep-wash-drain-a/fbx/SM_TL26_Interior_Sample.fbx'
FINAL = {p: s['file'] for p, s in sel('TL26HelmSeatB7R1').items()}; FINAL['SM_TL26_Interior_Sample'] = WASH
PEND = dict(FINAL, SM_TL26_SampleMain='candidate-b9-archive-cores-a/fbx/SM_TL26_SampleMain.fbx', SM_TL26_SampleControl='candidate-b9-archive-cores-a/fbx/SM_TL26_SampleControl.fbx',
            SM_TL26_HelmSeat='candidate-b8-helm-seat-material-a/fbx/SM_TL26_HelmSeat.fbx')
BASES = {'TL26Batch02': {p: s['file'] for p, s in sel('TL26Batch02').items()}, 'TL26Batch03': {p: s['file'] for p, s in sel('TL26Batch03').items()},
         'TL26HelmSeatB7R1': {p: s['file'] for p, s in sel('TL26HelmSeatB7R1').items()}}
CAMS = {'B2_05_prep_starboard_mat': ((500, 372, 162), (505, 520, 98), 83, 'TL26Batch02'), 'B3_07_prep_gloves_mat': ((545, 381.5, 162), (606, 381.5, 108), 62, 'TL26Batch03'),
        'B2_04_prep_work_mat': ((545, 322, 162), (632, 338, 106), 76, 'TL26Batch03'), 'B2_06_archive_turn_mat': ((296, 196, 162), (270, 500, 118), 60, 'TL26Batch03'),
        'B2_06_archive_near_mat': ((265, 420, 162), (262, 500, 122), 70, 'TL26Batch03')}
pieceName = {}
P = B.Pieces(j(ART, 'candidate-prep-wash-drain-a', 'data', 'pieces.npz'))
for i in np.flatnonzero(P.part == 'SM_TL26_Interior_Sample'): pieceName[pk(P.pts[P.off[i]:P.off[i + 1]])] = P.piece[i]
ST = {}
def rays(eye, tgt, hfov, nx=96, ny=54):
    e = np.array(eye, float); f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    th = np.tan(np.radians(hfov) / 2); tv = th * 9 / 16
    D = [f + (2 * (x + .5) / nx - 1) * th * r + (2 * (y + .5) / ny - 1) * tv * u for y in range(ny) for x in range(nx)]
    return e, np.array([d / np.linalg.norm(d) for d in D]), f, max(th, tv)
def first_hits(name, files, e, D, f, cone):
    if name not in ST: ST[name] = state(files)
    T, own, keys = ST[name]
    C = T - e; dist = np.linalg.norm(C, axis=2); cosang = (C @ f) / np.maximum(dist, 1e-9)        # keep tris with a corner inside the view cone (with margin)
    lim = np.cos(np.arctan(cone * 1.5) + 0.05); m = (cosang > lim).any(1)
    # also keep big tris that span the view (any edge long relative to distance)
    big = (np.linalg.norm(T[:, 1] - T[:, 0], axis=1) > 50) | (np.linalg.norm(T[:, 2] - T[:, 0], axis=1) > 50); m |= big
    idx = np.flatnonzero(m); Tm = T[idx]; out = []
    for d in D:
        t, k = B.ray_first(e, d, Tm); out.append(None if k is None else own[idx[k]])
    return out, keys
res = {}
for cam, (eye, tgt, hfov, base) in CAMS.items():
    e, D, f, cone = rays(eye, tgt, hfov); row = {'baseCaptureSet': base, 'rays': len(D)}
    for tag, files in (('final', FINAL), ('finalPlusPending', PEND)):
        hF, kF = first_hits(tag, files, e, D, f, cone); hB, kB = first_hits(base, BASES[base], e, D, f, cone)
        newVis = collections.Counter(); oldVis = collections.Counter()
        for a in hF:
            if a and a[1] not in kB.get(a[0], set()): newVis[a[0] + (':' + pieceName.get(a[1], '?') if a[0] == 'SM_TL26_Interior_Sample' else '')] += 1
        for b in hB:
            if b and b[1] not in kF.get(b[0], set()): oldVis[b[0]] += 1
        row[tag] = {'changedRaysFinalSide': dict(newVis.most_common()), 'changedRaysBaseSide': dict(oldVis.most_common()),
                    'changedFraction': round(sum(1 for a, b in zip(hF, hB) if (a and a[1] not in kB.get(a[0], set())) or (b and b[1] not in kF.get(b[0], set()))) / len(D), 4)}
    res[cam] = row; print(cam, json.dumps(row, ensure_ascii=False))
json.dump(res, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
