# ART-K01-04 (Claude, MAIN604): backup only. Does anything sit on the three side faces of part_00095 that the candidate moves inward?
# Sampled both ways (d03_geom.closest_on_tris) between the three SOURCE quads and every other part of the cockpit context. Read only.
# Usage: python k4_return_contacts.py <game root> <ctx npz> <out json>
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
GAME, CTX, OUT = sys.argv[1:4]; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); SD = os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1', 'staging-p3', 'source')); sys.path.insert(2, os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source'))
import fbx_raw, k4_geom as G
from d03_geom import closest_on_tris
m = fbx_raw.model_mesh(os.path.join(SD, 'FBX', 'batch_000.fbx'), 'part_00095'); SV = np.array(m['vertices'], float)[np.array(m['polygons'], int)] * 100.0
def samples(TR): return np.vstack([TR.reshape(-1, 3), TR.mean(1), (TR[:, 0] + TR[:, 1]) / 2, (TR[:, 1] + TR[:, 2]) / 2, (TR[:, 2] + TR[:, 0]) / 2])
z = np.load(CTX); meta = json.loads(str(z['meta'])); rep = {'reachCm': 5.0, 'faces': {}}
for name, pair in G.RETURN_FACES.items():
    Q = SV[list(pair)]; rows = []
    for k, mt in enumerate(meta):
        if mt['id'] == 'part_00095': continue
        TR = (z['v%d' % k] * 100.0)[z['t%d' % k]]; lo, hi = TR.reshape(-1, 3).min(0), TR.reshape(-1, 3).max(0); qlo, qhi = Q.reshape(-1, 3).min(0), Q.reshape(-1, 3).max(0)
        if (lo > qhi + 5).any() or (hi < qlo - 5).any(): continue
        d = min(float(closest_on_tris(samples(Q), TR).min()), float(closest_on_tris(samples(TR), Q).min()))
        if d <= 5.0: rows.append({'part': mt['id'], 'name': mt['name'], 'from': mt['from'], 'sampledDistanceCm': round(d, 3)})
    rep['faces'][name] = sorted(rows, key=lambda r: r['sampledDistanceCm']); print(name, [(r['part'], r['name'][:22], r['sampledDistanceCm']) for r in rep['faces'][name]])
json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1)
