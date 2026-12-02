# TL26 import prep (Claude, read only): the added FBX polygons whose corners do not match one pieces.npz face exactly (n-gons split by the exporter):
# name them by the piece whose faces contain all their corners. Usage: python -B r1_unnamed.py <out json>
import sys, os, json, collections
import numpy as np
sys.dont_write_bytecode = True
import b2_kit as B
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; j = os.path.join
pk = lambda P: tuple(sorted(map(tuple, np.round(np.asarray(P)[:, :3], 3) + 0.0)))
res = {}
for a, b in (('candidate-archive-cassette-faces-b', 'candidate-glovebox-glove-ports-a'), ('candidate-glovebox-glove-ports-a', 'candidate-prep-wash-drain-a')):
    pa, _, _ = B.read_fbx(j(ART, a, 'fbx', 'SM_TL26_Interior_Sample.fbx')); pb, _, _ = B.read_fbx(j(ART, b, 'fbx', 'SM_TL26_Interior_Sample.fbx'))
    add = collections.Counter(B.sig(p) for p in pb) - collections.Counter(B.sig(p) for p in pa)
    P = B.Pieces(j(ART, b, 'data', 'pieces.npz')); m = np.flatnonzero(P.part == 'SM_TL26_Interior_Sample')
    keys = {pk(P.pts[P.off[i]:P.off[i + 1]] * [1, -1, 1]) for i in m}
    owner = collections.defaultdict(set)                                     # corner position -> pieces using it
    for i in m:
        for c in np.round(P.pts[P.off[i]:P.off[i + 1]] * [1, -1, 1], 3) + 0.0: owner[tuple(c)].add(P.piece[i])
    OK = list(owner); OV = np.array(OK)
    out = collections.Counter(); sizes = collections.Counter()
    for p in pb:
        s = B.sig(p)
        if s not in add or pk(p[:, :3]) in keys: continue
        sets, dmax = [], 0.0
        for c in p[:, :3]:
            d = np.linalg.norm(OV - c, axis=1); k = int(d.argmin()); dmax = max(dmax, float(d[k])); sets.append(owner[OK[k]])
        common = set.intersection(*sets)
        out[(' / '.join(sorted(common)) or 'no common piece') + ' (max corner gap %.4f cm)' % dmax] += 1; sizes[len(p)] += 1
    res[b] = {'byPiece': dict(out), 'cornerCounts': dict(sizes)}
json.dump(res, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False))
