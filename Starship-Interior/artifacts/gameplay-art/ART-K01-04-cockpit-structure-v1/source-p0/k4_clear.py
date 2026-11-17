# ART-K01-04 (Claude, MAIN604): incremental neighbour check of the ADDED solids only. Plain Python, read only.
# For every added feature: sampled distance (triangle corners, centres, edge midpoints; d03_geom.closest_on_tris) to every other part of
# the cockpit context (installed MAIN600 / 602 / 603-era candidates where the game uses them) and to the other added features. The own
# backing part is reported separately: the feature is meant to be seated EMBED cm into it. Nothing here repeats an accepted old check.
# Usage: python k4_clear.py <game root> <ctx npz> <added npz> <out json>
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
GAME, CTX, ADD, OUT = sys.argv[1:5]; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source'))
from d03_geom import closest_on_tris
def load(p):
    z = np.load(p); meta = json.loads(str(z['meta'])); return [(m, z['v%d' % k] * 100.0, z['t%d' % k]) for k, m in enumerate(meta)]
def samples(TR): return np.vstack([TR.reshape(-1, 3), TR.mean(1), (TR[:, 0] + TR[:, 1]) / 2, (TR[:, 1] + TR[:, 2]) / 2, (TR[:, 2] + TR[:, 0]) / 2])
def one_way(S, TR, reach):
    lo, hi = TR.reshape(-1, 3).min(0), TR.reshape(-1, 3).max(0); m = np.linalg.norm(np.maximum(0, np.maximum(lo - S, S - hi)), axis=1) <= reach
    return float(closest_on_tris(S[m], TR).min()) if m.any() else None
def dist(TRa, TRb, reach):                                  # both ways: a small neighbour beside a large flat triangle is only found from its own samples
    d = [x for x in (one_way(samples(TRa), TRb, reach), one_way(samples(TRb), TRa, reach)) if x is not None]; return min(d) if d else None
ctx = load(CTX); add = load(ADD); REACH = 6.0; rep = {'reachCm': REACH, 'frame': 'raw cm (UE y mirrored); distances are frame independent', 'features': []}
feats = []
for m, V, T in add:
    k = 0
    for name, n in m['features']: feats.append((m['id'].split(':')[0], name, V[T[k:k + n]])); k += n
for pid, name, TR in feats:
    row = {'part': pid, 'feature': name, 'neighboursWithin%dCm' % REACH: [], 'otherAddedFeaturesWithin%dCm' % REACH: []}
    for m, V, T in ctx:
        d = dist(TR, V[T], REACH)
        if d is None or d > REACH: continue
        if m['id'] == pid: row['ownBackingPartDistanceCm'] = round(d, 3)
        else: row['neighboursWithin%dCm' % REACH].append({'part': m['id'], 'name': m['name'], 'from': m['from'], 'sampledDistanceCm': round(d, 3)})
    for pid2, name2, TR2 in feats:
        if name2 == name: continue
        d = dist(TR, TR2, REACH)
        if d is not None and d <= REACH: row['otherAddedFeaturesWithin%dCm' % REACH].append({'feature': name2, 'sampledDistanceCm': round(d, 3)})
    row['neighboursWithin%dCm' % REACH].sort(key=lambda x: x['sampledDistanceCm']); rep['features'].append(row)
    print('%-42s own %.3f | neighbours %s | added %s' % (name, row.get('ownBackingPartDistanceCm', -1), [(x['part'], x['name'][:20], x['sampledDistanceCm']) for x in row['neighboursWithin%dCm' % REACH]], [(x['feature'][:18], x['sampledDistanceCm']) for x in row['otherAddedFeaturesWithin%dCm' % REACH]]))
json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1)
