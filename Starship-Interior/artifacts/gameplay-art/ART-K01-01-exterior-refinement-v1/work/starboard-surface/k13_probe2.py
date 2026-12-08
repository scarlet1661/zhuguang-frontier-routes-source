# scratch probe 2 (MAIN423): for every blended ('b') corner, the source edge(s) its vertex lies on: fold and source normal split. Histogram for the located faces and for the whole part.
import sys, os, json, math, collections
import numpy as np
G = r"C:\Users\A\Documents\ChatGPT\游戏"; A = G + r"\Starship-Interior\artifacts\gameplay-art\ART-K01-01-exterior-refinement-v1"; W = A + r"\work\starboard-surface"; sys.path.insert(0, W); sys.dont_write_bytecode = True
import k1_fbx
PID = 'part_02488'; MAN = {p['id']: p for p in json.load(open(G + r"\Starship-Unreal-Lab\SourceData\import-manifest.json", encoding='utf-8'))['parts']}
LET = np.array(list(json.load(open(A + r"\candidate-starboard-section-p0\data\normal-sources.json", encoding='utf-8'))['parts'][PID])).reshape(-1, 3)
def geom(mm):
    CI = mm['starts'][:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; return P, mm['N'].astype(np.float64)[CI], AR, cr / np.maximum(2 * AR, 1e-30)[:, None]
P, CN, AR, FN = geom(k1_fbx.batch_models(A + r"\candidate-starboard-section-p0\fbx\part_02488.fbx", wanted={PID})[PID]); sP, sCN, sAR, sFN = geom(k1_fbx.batch_models(G + r"\Starship-Unreal-Lab\SourceData\FBX" + "\\" + MAN[PID]['fbx'], wanted={PID})[PID])
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
key = lambda v: tuple(np.round(v / 1e-5).astype(np.int64)); E = {}
for f in range(len(sP)):
    if sAR[f] < 1e-12: continue
    for c in range(3): a, b = key(sP[f, c]), key(sP[f, (c + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append((f, c))
EA, EB, EF, ES = [], [], [], []
for k, fs in E.items():
    f1, c1 = fs[0]; EA.append(sP[f1, c1]); EB.append(sP[f1, (c1 + 1) % 3])
    if len(fs) != 2: EF.append(180.0); ES.append(180.0); continue
    (f1, c1), (f2, c2) = fs; same = key(sP[f1, c1]) == key(sP[f2, (c2 + 1) % 3]); n2a, n2b = (sCN[f2, (c2 + 1) % 3], sCN[f2, c2]) if same else (sCN[f2, c2], sCN[f2, (c2 + 1) % 3])
    EF.append(float(angd(sFN[f1], sFN[f2]))); ES.append(max(float(angd(sCN[f1, c1], n2a)), float(angd(sCN[f1, (c1 + 1) % 3], n2b))))
EA, EB, EF, ES = np.array(EA), np.array(EB), np.array(EF), np.array(ES); ED = EB - EA; EL2 = np.maximum((ED * ED).sum(1), 1e-30)
pts = P.reshape(-1, 3); MAXS = np.zeros(len(pts)); MAXF = np.zeros(len(pts))                       # strongest source split / fold among the source edges through each corner position
for s in range(0, len(pts), 1500):
    q = pts[s:s + 1500]; t = np.clip(((q[:, None, :] - EA[None]) * ED[None]).sum(-1) / EL2[None], 0, 1); d = np.linalg.norm(q[:, None, :] - (EA[None] + t[..., None] * ED[None]), axis=-1) * 100; on = d < 0.05
    MAXS[s:s + 1500] = np.where(on, ES[None], 0).max(1); MAXF[s:s + 1500] = np.where(on, EF[None], 0).max(1)
MAXS = MAXS.reshape(-1, 3); MAXF = MAXF.reshape(-1, 3); isb = LET == 'b'
bins = [0, 2, 5, 10, 15, 20, 30, 45, 60, 90, 181]
print('source normal split at the strongest source edge through the corner, all b corners:', np.histogram(MAXS[isb], bins)[0].tolist(), 'bins', bins)
print('source fold at the strongest source edge through the corner, all b corners       :', np.histogram(MAXF[isb], bins)[0].tolist())
mv = angd(CN, np.zeros_like(CN) + 0) if False else None
# how far is each b corner from the source normal field at its position? (needs the source face it lies on)
cen = P.mean(1); MAP = np.full(len(P), -1)
def bary(s, p):
    v0, v1, v2 = sP[s, 1] - sP[s, 0], sP[s, 2] - sP[s, 0], p - sP[s, 0]; d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1; d20, d21 = v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; return np.stack([1 - v - w, v, w], -1)
for s in range(len(sP)):
    if sAR[s] < 1e-12: continue
    cand = np.nonzero(((FN @ sFN[s]) > math.cos(math.radians(1.0))) & (np.abs((cen - sP[s, 0]) @ sFN[s]) < 5e-4) & (MAP < 0))[0]
    if len(cand): w = bary(s, cen[cand]); MAP[cand[(w >= -1e-4).all(1)]] = s
SN = np.zeros_like(CN)
for f in range(len(P)):
    w = np.clip(bary(int(MAP[f]), P[f]), 0, 1); SN[f] = unit((sCN[int(MAP[f])][None, :, :] * w[:, :, None]).sum(1))
dev = angd(CN, SN); print('installed normal vs source field: s corners max %.2f | t corners max %.2f | b corners median %.2f p90 %.2f max %.2f' % (dev[LET == 's'].max(), dev[LET == 't'].max(), np.median(dev[isb]), np.percentile(dev[isb], 90), dev[isb].max()))
for lo, hi in ((0, 10), (10, 20), (20, 30), (30, 45), (45, 181)):
    m = isb & (MAXF >= lo) & (MAXF < hi); print('  b corners with strongest source fold %3d-%3d: %4d | deviation from the source field median %.1f p90 %.1f | source split median %.1f' % (lo, hi, int(m.sum()), np.median(dev[m]) if m.any() else 0, np.percentile(dev[m], 90) if m.any() else 0, np.median(MAXS[m]) if m.any() else 0))
np.savez(os.path.join(W, 'out', 'probe2.npz'), MAXS=MAXS, MAXF=MAXF, dev=dev, MAP=MAP, SN=SN)
