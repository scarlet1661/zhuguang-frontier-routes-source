# ART-K01-01 hull continuity prep (Claude, MAIN417 / MAIN418): independent check of the delivery. numpy + PIL, read only except <out dir>/checks.json.
# It does not reuse the scan mapping: the source batch, the base FBX and the pending candidate FBX are read again and every listed face is compared
# directly; the texture pages and the range image are read again too.
# Usage: python k7_check.py <游戏 root> <source dir> <ART-K01-01 dir> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
G, SRC, ART, OUT = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
R = json.load(open(os.path.join(OUT, 'scope.json'), encoding='utf-8')); PR = json.load(open(os.path.join(SRC, 'k7_params.json'), encoding='utf-8')); MK = json.load(open(os.path.join(OUT, 'mark-log.json'), encoding='utf-8'))
HID = R['part']; C = []
def add(name, ok, detail=None): C.append({'check': name, 'pass': bool(ok), 'detail': detail}); print(('PASS ' if ok else 'FAIL ') + name, '' if detail is None else json.dumps(detail, ensure_ascii=False)[:300])
# 1 sources unchanged
bad = [e['path'] for e in R['sourceIndex'] if e['sha256'] is None or sha(gp(e['path'])) != e['sha256']]; add('every source in sourceIndex exists and has the recorded SHA', not bad, {'files': len(R['sourceIndex']), 'changed': bad})
# 2 every listed face read again from the three FBX files
S = k1_fbx.batch_models(gp(PR['source']['fbx']), wanted={HID})[HID]; B = k1_fbx.batch_models(gp(PR['installedFbx'][HID]['path']), wanted={HID})[HID]; K = k1_fbx.batch_models(gp(PR['starboardFore']['fbx']), wanted={HID})[HID]
def tp(mm, f): return mm['V'][mm['corners'][mm['starts'][f] + np.arange(3)]]
ROLE = {'mat_0239': 'hullPaint', 'mat_0237': 'structure'}; dev = 0.0; n = 0; wrong = []
for g, rows in R['blockFaces'].items():
    for sf, bt, slot, role in rows:
        d = float(np.abs(tp(S, sf) - tp(B, bt)).max()); dev = max(dev, d); n += 1
        if d > 2e-6 or S['slots'][S['mat'][sf]] != slot or B['slots'][B['mat'][bt]] != slot or ROLE[slot] != role or K['slots'][K['mat'][bt]] != slot: wrong.append([g, sf, bt])
add('each block row: source face and base triangle hold the same three positions and the listed slot, in the base and in the pending candidate', not wrong, {'rows': n, 'maxPositionDeviationM': dev, 'wrong': wrong[:5]})
# 3 sets
blocks = {g: {r[0] for r in rows} for g, rows in R['blockFaces'].items()}; btri = {g: [r[1] for r in rows] for g, rows in R['blockFaces'].items()}
prot = {k: set(v['sourceFaces']) for k, v in R['protectedSets'].items() if k != 'notProposed'}; names = list(blocks)
pair = {a + ' x ' + b: len(blocks[a] & blocks[b]) for i, a in enumerate(names) for b in names[i + 1:]}; over = {b + ' x ' + p: len(blocks[b] & prot[p]) for b in blocks for p in prot}
add('blocks are pairwise disjoint and have no repeated face', not any(pair.values()) and all(len(blocks[g]) == len(R['blockFaces'][g]) == len(set(btri[g])) for g in blocks), pair)
add('zero overlap between every block and every protected / occupied set', not any(over.values()), {'pairs': len(over), 'overlapping': sum(1 for v in over.values() if v)})
SC = json.load(open(gp(PR['starboardScope']['path']), encoding='utf-8'))
ex = {'proposedFore': set(SC['faceLists']['proposedFore']), 'mustExclude': {e['face'] for e in SC['mustExclude']}, 'pendingEngineering': {e['face'] for e in SC['pendingEngineering']}}
add('protected lists equal the prep-starboard-hull lists (598 / 118 / 97)', prot['occupiedStarboardFore'] == ex['proposedFore'] and prot['protectedDoorStairs'] == ex['mustExclude'] and prot['protectedPending'] == ex['pendingEngineering'],
    {k: len(v) for k, v in ex.items()})
add('the starboard aft visible block is a subset of prep-starboard-hull proposedAft; top and stern blocks hold none of the starboard rule faces', blocks['starboardAftVisible'] <= set(SC['faceLists']['proposedAft']) and
    not ((blocks['topFore'] | blocks['topAft'] | blocks['stern']) & set(SC['faceLists']['rule'])), {'aftVisible': len(blocks['starboardAftVisible'])})
m0241 = B['slots'].index('mat_0241'); kport = B['slots'].index('mat_k01port'); allb = np.array(sorted(t for g in btri for t in btri[g]))
add('no block triangle is on mat_0241 or on the installed port slot; none is on the pending fifth slot of the candidate', not ((B['mat'][allb] == m0241) | (B['mat'][allb] == kport)).any() and not (K['mat'][allb] == len(K['slots']) - 1).any(),
    {'triangles': int(len(allb)), 'candidateSlots': K['slots']})
add('the candidate changes material only on the 598 listed triangles', sorted(np.nonzero(K['mat'] != B['mat'])[0].tolist()) == sorted(R['protectedSets']['occupiedStarboardFore']['baseTriangles']), int((K['mat'] != B['mat']).sum()))
P = R['partition']; nT = len(B['starts'])
add('partition counts add up to the base triangles; pixels add up to the hull pixels of both views', sum(P[g]['faces'] for g in P) == nT == len(R['mapping']['sourceFaceOfBaseTriangle']) and
    all(sum(P[g]['views'][v]['pixels'] for g in P if P[g]['faces']) == R['views'][v]['hullPixels'] for v in R['views']), {'triangles': nT, 'hullPixels': {v: R['views'][v]['hullPixels'] for v in R['views']}})
# 4 outward normals of the blocks (read again)
def nrm(bt):
    q = tp(B, bt) * np.array([1.0, -1.0, 1.0]); c = -np.cross(q[1] - q[0], q[2] - q[0]); return c / max(np.linalg.norm(c), 1e-18)
add('block normals follow the rule (top: z > 0.5, stern: x < -0.5)', all(nrm(t)[2] > 0.5 for g in ('topFore', 'topAft') for t in btri[g]) and all(nrm(t)[0] < -0.5 for t in btri['stern']), None)
# 5 reusable rectangles read again from the pages
TH = R['materialOptions']['searchThresholds']; okp = True; det = {}
for name, pg in R['pages'].items():
    bc = np.asarray(Image.open(gp(pg['bcPath'])).convert('RGB')).astype(np.int16); orm = np.asarray(Image.open(gp(pg['ormPath'])).convert('RGB')).astype(np.int16)
    okp &= sha(gp(pg['bcPath'])) == pg['bcSha256'] and sha(gp(pg['ormPath'])) == pg['ormSha256'] and bc.shape[0] == pg['size']
    for role, r in pg['roles'].items():
        if not r.get('rect'): continue
        q = r['rect']; a = orm[q['yPx']:q['yPx'] + q['hPx'], q['xPx']:q['xPx'] + q['wPx']]; b = bc[q['yPx']:q['yPx'] + q['hPx'], q['xPx']:q['xPx'] + q['wPx']]; look = R['materialOptions']['rolePageValues'][role]['look']
        good = a[..., 0].min() >= TH['aoMin'] and a[..., 2].max() == 0 and np.abs(b - np.array(look['bc'], np.int16)).max() <= TH['baseColourTol'] and np.abs(a[..., 1] - look['rough']).max() <= TH['roughTol']
        okp &= bool(good); det[name + '/' + role] = [q['wPx'], q['hPx'], int(a[..., 0].min())]
add('every listed reusable rectangle holds only role texels within the thresholds (pages read again, SHA as recorded)', okp, det)
# 6 material cost numbers against the MAIN418 budget
b = open(gp('Starship-Unreal-Lab/Automation/Evidence/Exterior418/material-budget.json'), 'rb').read(); BUD = json.loads(b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8-sig'))
O = {o['id']: o for o in R['materialOptions']['options']}; inc = BUD['incrementalPairCosts']
add('option costs equal the MAIN418 budget (1K / 2K pair, installed and pending baselines); R1 adds no slot and no texture',
    abs(O['N1']['addedFullMipMiB']['BC1'] * 1048576 - inc['1024']['fullMipBC1Bytes']) < 6000 and abs(O['N2']['addedFullMipMiB']['BC3orBC7'] * 1048576 - inc['2048']['fullMipBC3orBC7Bytes']) < 6000 and
    R['materialOptions']['baseline']['installedMAIN416']['slotSections'] == BUD['installedMAIN416']['slotSections'] and O['R1']['newSlots'] == 0 and O['R1']['newTextures'] == 0 and O['N1']['newSlots'] == 1,
    {'installedSlotSections': BUD['installedMAIN416']['slotSections'], 'pendingSlotSections': BUD['pendingMAIN417']['slotSections']})
# 7 the range image
OP = gp(PR['originals']['engOblique']['path']); org = np.asarray(Image.open(OP).convert('RGB')); im = np.asarray(Image.open(os.path.join(OUT, 'range-on-original.png')).convert('RGB'))
diff = (org != im).any(-1); Z = np.load(os.path.join(OUT, 'idbuf.npz')); allow = Z['id_engOblique'] >= 0; x0, y0, x1, y1 = MK['legendPanel']; allow[y0:y1 + 1, x0:x1 + 1] = True
for t, (x, y) in MK['tags'].items(): allow[y - 16:y + 17, x - 30:x + 31] = True
add('range image: same size as the original, original file unchanged, differences only on ship pixels, the tags and the legend panel', im.shape == org.shape == (1080, 1920, 3) and sha(OP) == PR['originals']['engOblique']['sha256'] and
    sha(os.path.join(OUT, 'range-on-original.png')) == MK['sha256'] and not (diff & ~allow).any(), {'differingPixels': int(diff.sum()), 'outsideAllowed': int((diff & ~allow).sum())})
add('only one image in the delivery', sorted(f for f in os.listdir(OUT) if f.lower().endswith('.png') and not f.startswith('align_')) == ['range-on-original.png'], None)
# 8 README numbers
md = open(os.path.join(OUT, 'README.md'), encoding='utf-8').read(); T1 = R['blocks']['topFore']
need = [format(T1['views']['engOblique']['pixels'], ','), '%.1f m²' % T1['areaM2'], 'MI_K01Port', 'range-on-original.png', '面范围批准前不制作模型或贴图', 'installed` 都是 false']
add('README carries the selected block numbers, the reuse instance and the stop statement', all(s in md for s in need), [s for s in need if s not in md])
json.dump({'task': R['task'], 'checks': C, 'passed': sum(1 for c in C if c['pass']), 'total': len(C)}, open(os.path.join(OUT, 'checks.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K7_CHECK', sum(1 for c in C if c['pass']), 'of', len(C)); sys.exit(0 if all(c['pass'] for c in C) else 1)
