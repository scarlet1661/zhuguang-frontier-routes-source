# TL26 import prep (Claude, read only): follow SM_TL26_Interior_Sample through engineering's last isolated file (b3-g2) -> rack faces B -> glove ports A -> wash drain A
# straight from the FBX files. Per step: polygons added / removed (per-corner signature: position, normal, UV0, UV1), named by the piece names of that package's
# pieces.npz (matched by corner positions), and whether every step's additions are still in the final file and none of its removals came back.
# Usage: python -B r1_chain.py <out json>
import sys, os, json, collections, hashlib
import numpy as np
sys.dont_write_bytecode = True
import b2_kit as B
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; j = os.path.join
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CHAIN = ['candidate-b3-g2-glovebox-a', 'candidate-archive-cassette-faces-b', 'candidate-glovebox-glove-ports-a', 'candidate-prep-wash-drain-a']
SEL = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\TL26HelmSeatB7R1\selection.json'
out = {'engineeringAssembly': {}, 'files': {}, 'steps': [], 'survival': {}, 'final': {}}
S = json.load(open(SEL, encoding='utf-8'))
out['engineeringAssembly'] = {k: S[k]['SM_TL26_Interior_Sample'] for k in ('before', 'after') if k in S}
pk = lambda P: tuple(sorted(map(tuple, np.round(np.asarray(P)[:, :3], 3) + 0.0)))     # corner positions only, order free
D = {}
for n in CHAIN:
    f = j(ART, n, 'fbx', 'SM_TL26_Interior_Sample.fbx'); h = sha(f)
    rows = dict(reversed(l.rstrip('\n').split('  ', 1)) for l in open(j(ART, n, 'SHA256SUMS.txt'), encoding='utf-8'))
    polys, meta, V = B.read_fbx(f); K = collections.Counter(B.sig(p) for p in polys)
    lab = {}
    pz = j(ART, n, 'data', 'pieces.npz')
    if os.path.exists(pz):
        P = B.Pieces(pz); m = P.part == 'SM_TL26_Interior_Sample'
        for i in np.flatnonzero(m): lab[pk(P.pts[P.off[i]:P.off[i + 1]] * [1, -1, 1])] = P.piece[i]
    named = {B.sig(p): lab.get(pk(p[:, :3])) for p in polys}
    D[n] = dict(K=K, polys=polys, named=named, meta=meta)
    out['files'][n] = {'file': n + '/fbx/SM_TL26_Interior_Sample.fbx', 'sha256': h, 'inSHA256SUMS': rows.get('fbx/SM_TL26_Interior_Sample.fbx') == h, 'polygons': len(polys),
                       'triangles': int(sum(len(p) - 2 for p in polys)), 'slot': meta['materialName'].split(b'\x00')[0].decode(), 'uvLayers': meta['uvLayers'], 'piecesNpz': os.path.exists(pz),
                       'polygonsNamedByPieces': int(sum(1 for p in polys if pk(p[:, :3]) in lab))}
def names(sigs, src):
    c = collections.Counter(src.get(s) or '?' for s in sigs.elements()); return dict(sorted(c.items()))
def bbox(sigs):
    if not sum(sigs.values()): return None
    P = np.array([c[:3] for s in sigs for c in s]); return [np.round(P.min(0), 2).tolist(), np.round(P.max(0), 2).tolist()]   # FBX frame (UE y = -this y)
adds, rems = {}, {}
for a, b in zip(CHAIN, CHAIN[1:]):
    Ka, Kb = D[a]['K'], D[b]['K']; add = Kb - Ka; rem = Ka - Kb; adds[b], rems[b] = add, rem
    # what this step removed that an earlier step had added (overwrite of earlier work)
    hit = {e: int(sum((rem & adds[e]).values())) for e in adds if e != b}
    out['steps'].append({'from': a, 'to': b, 'equal': int(sum((Ka & Kb).values())), 'removed': int(sum(rem.values())), 'added': int(sum(add.values())),
                         'removedPieces': names(rem, D[a]['named']), 'addedPieces': names(add, D[b]['named']), 'removedBoxFbx': bbox(rem), 'addedBoxFbx': bbox(add),
                         'removedFromEarlierSteps': hit, 'metaEqual': {k: D[a]['meta'][k] == D[b]['meta'][k] for k in D[a]['meta']}})
KF = D[CHAIN[-1]]['K']; K0 = D[CHAIN[0]]['K']
for e in adds:
    lost = adds[e] - KF; back = rems[e] & KF
    out['survival'][e] = {'added': int(sum(adds[e].values())), 'stillInFinal': int(sum((adds[e] & KF).values())), 'lostInFinal': int(sum(lost.values())), 'lostPieces': names(lost, D[e]['named']),
                          'removedComeBack': int(sum(back.values())), 'removedComeBackPieces': names(back, D[CHAIN[CHAIN.index(e) - 1]]['named'])}
# final against engineering's file: does final = base - (all removals) + (all additions)?
allAdd = sum(adds.values(), collections.Counter()); allRem = sum(rems.values(), collections.Counter())
exp = (K0 - allRem) + (allAdd - allRem)                     # additions later removed cancel
netAdd = KF - K0; netRem = K0 - KF
out['final'] = {'vsEngineering': {'equal': int(sum((K0 & KF).values())), 'removed': int(sum(netRem.values())), 'added': int(sum(netAdd.values())),
                                  'removedPieces': names(netRem, D[CHAIN[0]]['named']), 'addedPieces': names(netAdd, D[CHAIN[-1]]['named'])},
                'equalsComposedSteps': exp == KF, 'composedMinusFinal': int(sum((exp - KF).values())), 'finalMinusComposed': int(sum((KF - exp).values()))}
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for s in out['steps']: print(s['to'], 'eq', s['equal'], 'rem', s['removed'], 'add', s['added'], 'hitsEarlier', s['removedFromEarlierSteps'])
for e, v in out['survival'].items(): print('SURVIVE', e, v['added'], v['stillInFinal'], 'lost', v['lostInFinal'], v['lostPieces'], 'back', v['removedComeBack'])
print('FINAL', out['final']['vsEngineering']['equal'], out['final']['vsEngineering']['removed'], out['final']['vsEngineering']['added'], 'composed', out['final']['equalsComposedSteps'])
for n, f in out['files'].items(): print(n, f['sha256'][:8], f['inSHA256SUMS'], f['polygons'], f['triangles'], f['slot'], f['polygonsNamedByPieces'])
