# ART-FLIGHT-03 candidate-p0 (Claude, MAIN528): reproducible CPU projection of the quantum layer meshes into the recorded Route527 frames, to test
# which of three explanations matches the hard boundary seen in quantum-exterior.png (V527-01): (1) mesh ends / seams and the vertex-colour fade,
# (2) screen-aligned HUD masks, (3) opaque-depth clipping. Read-only; no Unreal write, no render.
# Inputs (SHA checked against the MAIN528 contract where listed): the Route527 frame and phase-108 receipt (camera X / Y / Z, pitch, yaw, FOV per
# frame), the native material readback (fx-inspection/materials.json: shader text, mesh bounds), and the authored FX FBX (ART-FLIGHT-01 staging-p1,
# whose raw bounds equal the native bounds). Axis: raw FBX = (UE x, -UE y, UE z) (exporter Lcl Rotation 0, 0, 180, as every C03 / FLIGHT asset).
# ASSUMED (not recorded in Route527): the AWayfarerFlightVisuals actor - spawned with a default transform - sits at the world origin with identity
# rotation, and the sheath / streak parts at relative identity (FlightVisuals.cpp gives no other transform for them). A sensitivity row moves it by
# the cockpit-camera offset (0, 0, 98.5) to show how much that assumption matters. Usage: python f03_project.py <out dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FLIGHT-03-quantum-boundary-main528.json'); CON_SHA = 'afc381c257fa8321e53272e18f904170120a3adc87b8f5b9fe07d281f8990a25'; assert sha(CON) == CON_SHA
CT = json.load(open(CON, encoding='utf-8')); SRC = {os.path.basename(s['path']): s['path'] for s in CT['sources']}
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
R527 = os.path.dirname(SRC['originals-for-claude.json']); FR = os.path.join(R527, 'terminal', 'shipping', '1080')
REC = json.loads(open(SRC['phase-108.json'], 'rb').read().decode('utf-16')); SAMPLES = {s['file']: s for s in REC['presentationMetrics']['samples']}
ORIG = json.load(open(SRC['originals-for-claude.json'], encoding='utf-8')); OSHA = {os.path.basename(i['path']): i['sha256'] for i in ORIG['images']}
MAT = json.load(open(SRC['materials.json'], encoding='utf-8'))
FBXDIR = os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'fbx')
def parse_vec(s): return {kv.split('=')[0]: float(kv.split('=')[1]) for kv in s.split()}
def camera(sample, W=1920, H=1080):
    c = parse_vec(sample['camera']); r = parse_vec(sample['rotation']); P, Y = math.radians(r['P']), math.radians(r['Y'])
    eye = np.array([c['X'], c['Y'], c['Z']]); f = np.array([math.cos(P) * math.cos(Y), math.cos(P) * math.sin(Y), math.sin(P)])
    right = np.array([-math.sin(Y), math.cos(Y), 0.0]); up = np.array([-math.sin(P) * math.cos(Y), -math.sin(P) * math.sin(Y), math.cos(P)])
    foc = (W / 2) / math.tan(math.radians(sample['fov']) / 2)                             # UE FOV is horizontal
    def proj(Pw):
        d = Pw - eye; z = d @ f; return np.stack([W / 2 + foc * (d @ right) / z, H / 2 - foc * (d @ up) / z], -1), z
    return proj, eye, f
def mesh(name):
    p = os.path.join(FBXDIR, name + '.fbx'); doc = K.read(p); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    c = [k for k in g.kids if k.name == 'LayerElementColor']; VC = None
    if c: C = K.value(c[0].one('Colors').props[0]).reshape(-1, 4); CI = K.value(c[0].one('ColorIndex').props[0]); VC = C[CI]
    T, TB = [], []
    for s, e in zip(starts, ends):
        for k in range(1, e - s):
            T.append([corner[s], corner[s + k], corner[s + k + 1]]); TB.append([VC[s, 2], VC[s + k, 2], VC[s + k + 1, 2]] if VC is not None else [1, 1, 1])
    return {'file': p, 'sha256': sha(p), 'V': V, 'T': np.array(T), 'B': np.array(TB, float), 'bounds': [V.min(0).round(3).tolist(), V.max(0).round(3).tolist()]}
def raster(P2, Z, T, B, W=1920, H=1080):
    """per-pixel max vertex-colour b of the projected triangles in front of the camera (two-sided)"""
    cov = np.zeros((H, W), np.float32); hit = np.zeros((H, W), bool)
    for t, b in zip(T, B):
        if (Z[t] <= 1).any(): continue
        p = P2[t]; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        if x0 > x1 or y0 > y1: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den; l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den; l3 = 1 - l1 - l2; m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any(): continue
        v = l1 * b[0] + l2 * b[1] + l3 * b[2]; sub = cov[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], v[m]); hit[y0:y1 + 1, x0:x1 + 1] |= m
    return cov, hit
def open_edges(T):
    E = {}
    for t in T:
        for i in range(3): k = tuple(sorted((int(t[i]), int(t[(i + 1) % 3])))); E[k] = E.get(k, 0) + 1
    return [k for k, c in E.items() if c == 1]
def observed_patch(img):
    """the textured flow patch: high local luminance variation (the flow texture) inside a smooth background; returns mask and its hard edges"""
    L = img.mean(2); k = 7; pad = np.pad(L, k, mode='edge'); cs = pad.cumsum(0).cumsum(1); cs2 = (pad ** 2).cumsum(0).cumsum(1)
    def box(a): return a[2 * k:, 2 * k:] - a[:-2 * k, 2 * k:] - a[2 * k:, :-2 * k] + a[:-2 * k, :-2 * k]
    n = (2 * k) ** 2; mu = box(cs)[:L.shape[0], :L.shape[1]] / n; var = box(cs2)[:L.shape[0], :L.shape[1]] / n - mu ** 2
    return np.sqrt(np.maximum(var, 0))
os.makedirs(OUT, exist_ok=True); RES = {'contract': CON_SHA, 'axis': 'UE = (raw.x, -raw.y, raw.z); exporter Lcl Rotation (0, 0, 180)', 'assumedActorTransform': 'world origin, identity (not recorded)', 'frames': {}}
SHEATH, STREAK = mesh('SM_FX_QuantumSheath'), mesh('SM_FX_CruiseStreaks')
RES['meshes'] = {m: {'file': os.path.relpath(d['file'], GAME).replace(os.sep, '/'), 'sha256': d['sha256'], 'boundsUE': d['bounds'], 'triangles': int(len(d['T']))} for m, d in (('SM_FX_QuantumSheath', SHEATH), ('SM_FX_CruiseStreaks', STREAK))}
nb = MAT['mesh']; RES['boundsCheck'] = {'nativeMin': nb['boundsMin'], 'nativeMax': nb['boundsMax'], 'fbxMinUE': SHEATH['bounds'][0], 'fbxMaxUE': SHEATH['bounds'][1],
                                        'maxAbsErrorCm': round(float(np.abs(np.r_[np.array(nb['boundsMin']) - SHEATH['bounds'][0], np.array(nb['boundsMax']) - SHEATH['bounds'][1]]).max()), 4)}
vb = SHEATH['B'].reshape(-1); vx = SHEATH['V'][SHEATH['T'].reshape(-1)]
RES['sheathFade'] = {'vcBlueValues': sorted(set(np.round(vb, 2).tolist())), 'xWhereB0': np.round([vx[vb < .01, 0].min(), vx[vb < .01, 0].max()], 1).tolist() if (vb < .01).any() else None,
                     'xWhereB1': np.round([vx[vb > .99, 0].min(), vx[vb > .99, 0].max()], 1).tolist() if (vb > .99).any() else None}
oe = open_edges(SHEATH['T']); RES['sheathOpenEdges'] = len(oe)
for fname in ('quantum-exterior.png',):
    p = os.path.join(FR, fname); assert sha(p) == OSHA[fname]; img = np.asarray(Image.open(p).convert('RGB')).astype(float); smp = SAMPLES[fname]
    std = observed_patch(img); patch = std > 6.0
    rows = {}
    for label, off in (('assumed origin', np.zeros(3)), ('sensitivity: +98.5 Z', np.array([0, 0, 98.5]))):
        proj, eye, fwd = camera(smp); P2, Z = proj(SHEATH['V'] + off); cov, hit = raster(P2, Z, SHEATH['T'], SHEATH['B'])
        Q2, QZ = proj(STREAK['V'] + off); scov, shit = raster(Q2, QZ, STREAK['T'], STREAK['B'])
        inside = hit & (cov > .05)
        # where are the observed hard edges relative to the projected sheath? sample the two measured edges
        vert = [(971.5, y) for y in range(150, 291, 10)]; topE = []
        for x in range(60, 961, 60):
            col = std[40:320, x]; ys = np.nonzero(col > 6.0)[0]
            if len(ys): topE.append((x, 40 + int(ys[0])))
        def at(pts): return [{'px': [round(a, 1), b], 'sheathCovered': bool(hit[int(b), int(a)]), 'sheathFadeB': round(float(cov[int(b), int(a)]), 3), 'streakCovered': bool(shit[int(b), int(a)])} for a, b in pts]
        # projected open edges of the sheath that pass within 25 px of the measured vertical edge
        near = []
        for a, b in oe:
            if Z[a] <= 1 or Z[b] <= 1: continue
            pa, pb = P2[a], P2[b]
            for t in np.linspace(0, 1, 21):
                q = pa + t * (pb - pa)
                if abs(q[0] - 971.5) < 25 and 150 <= q[1] <= 290: near.append([round(float(q[0]), 1), round(float(q[1]), 1)]); break
        iou = float((inside & patch).sum()) / max(1, float((inside | patch).sum()))
        rows[label] = {'sheathCoverageFrac': round(float(hit.mean()), 4), 'sheathFadedCoverageFrac(b>0.05)': round(float(inside.mean()), 4), 'streakCoverageFrac': round(float(shit.mean()), 4),
                       'observedPatchFrac': round(float(patch.mean()), 4), 'iouSheathVsPatch': round(iou, 4), 'verticalEdgeSamples': at(vert), 'topEdgeSamples': at(topE), 'sheathOpenEdgeNearVertical': near[:10],
                       'eyeUE': eye.round(3).tolist(), 'forward': fwd.round(5).tolist()}
        if label == 'assumed origin': KEEP = (cov, hit, scov, shit, P2, Z, oe)
    RES['frames'][fname] = {'sha256': OSHA[fname], 'camera': smp['camera'], 'rotation': smp['rotation'], 'fov': smp['fov'], 'phase': smp['phase'], 'fxVisible': smp['fx']['fxVisible'], 'streakLength': smp['fx']['streakLength'], 'rows': rows}
    # analysis image 1: projected sheath fade (blue), streak coverage (green outline), open edges (red) over the frame, plus the measured edges (yellow)
    cov, hit, scov, shit, P2, Z, oe = KEEP; base = img.copy(); base[hit] = base[hit] * .55 + np.array([40, 90, 255])[None] * .45 * cov[hit][:, None]
    im = Image.fromarray(base.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for a, b in oe:
        if Z[a] > 1 and Z[b] > 1: d.line([tuple(P2[a]), tuple(P2[b])], fill=(255, 40, 40), width=2)
    edge = np.zeros_like(shit); edge[1:-1, 1:-1] = shit[1:-1, 1:-1] & ~(shit[:-2, 1:-1] & shit[2:, 1:-1] & shit[1:-1, :-2] & shit[1:-1, 2:]); ys, xs = np.nonzero(edge); im_a = np.asarray(im).copy(); im_a[ys, xs] = [60, 255, 90]; im = Image.fromarray(im_a); d = ImageDraw.Draw(im)
    d.line([(971.5, 150), (971.5, 290)], fill=(255, 230, 0), width=3)
    for x, y in [tuple(s['px']) for s in rows['assumed origin']['topEdgeSamples']]: d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(255, 230, 0), width=2)
    im.save(os.path.join(OUT, 'F03_quantum-exterior_projection.png'))
# ------------------------------------------------------------------ measured hard edges in the frame and their test against the three explanations
img = np.asarray(Image.open(os.path.join(FR, 'quantum-exterior.png')).convert('RGB')).astype(float); Lm = img.mean(2); BR = img[:, :, 2] - img[:, :, 0]
def fit(pts, vertical):
    P = np.array(pts, float)
    for _ in range(3):
        A = np.c_[P[:, 1], np.ones(len(P))] if vertical else np.c_[P[:, 0], np.ones(len(P))]; yv = P[:, 0] if vertical else P[:, 1]; k, c = np.linalg.lstsq(A, yv, rcond=None)[0]
        res = yv - A @ [k, c]; keep = np.abs(res) <= max(3.0, 2.5 * np.std(res))
        if keep.all(): break
        P = P[keep]
    return {'form': 'x = k*y + c' if vertical else 'y = k*x + c', 'k': round(float(k), 5), 'c': round(float(c), 2), 'points': int(len(P)), 'rmsPx': round(float(np.sqrt(np.mean(res[keep] ** 2))), 2), 'span': [P.min(0).round(1).tolist(), P.max(0).round(1).tolist()]}
ptsA = []
for x in range(40, 961, 20):                                                                 # A: golden background above -> bluish flow below (B - R rises)
    col = np.convolve(BR[:, x], np.ones(5) / 5, 'same'); g = np.diff(col[30:260]); y = 30 + int(np.argmax(g))
    if g.max() > 4: ptsA.append((x, y))
ptsB = [(int(np.argmax(np.abs(np.diff(Lm[y, 950:995]))) + 950) + .5, y) for y in range(160, 281, 8)]
ptsC = []
for y in range(226, 289, 4):                                                                 # C: black zone (luma ~0) -> cloud planet with flow; only rows below the
    row = np.convolve(Lm[y], np.ones(9) / 9, 'same'); xs = np.nonzero(row[1300:1700] > 12)[0]  # sheath silhouette (above it no effect is expected anyway)
    if len(xs): ptsC.append((1300 + int(xs[0]), y))
EDGES = {'A (slanted top of the left flow patch)': (fit(ptsA, False), ptsA), 'B (vertical right side of the left flow patch)': (fit(ptsB, True), ptsB), 'C (black zone -> cloud planet with flow)': (fit(ptsC, True), ptsC)}
def bg_step(pts, side, d=6, span=3):
    """mean |left-right| (or above-below) colour step just across the edge, outside the flow (rows / columns given)"""
    out = []
    for x, y in pts:
        x, y = int(x), int(y)
        if side == 'h': a, b = img[y, max(0, x - d - span):x - d].mean(0), img[y, x + d:x + d + span].mean(0)
        else: a, b = img[max(0, y - d - span):y - d, x].mean(0), img[y + d:y + d + span, x].mean(0)
        out.append(float(np.abs(a - b).mean()))
    return round(float(np.mean(out)), 1)
cov0, hit0 = KEEP[0], KEEP[1]
proj1, _, _ = camera(SAMPLES['quantum-exterior.png']); P2r, Zr = proj1(SHEATH['V'] + [0, 0, 98.5]); cov1, hit1 = raster(P2r, Zr, SHEATH['T'], SHEATH['B'])
def top_of(hit, x): ys = np.nonzero(hit[:, x])[0]; return int(ys[0]) if len(ys) else None
HUD = {'tabs top-left': [30, 24, 426, 72], 'buttons top-right': [1444, 24, 1890, 72], 'route panel bottom': [704, 920, 1214, 1044]}       # measured on the frame, +-4 px
HUDp = {k: [v[0] - 6, v[1] - 6, v[2] + 6, v[3] + 6] for k, v in HUD.items()}                  # FlightEffectMasks pads every panel by 6 px
def hud_dist(x, y): return min(max(r[0] - x, 0, x - r[2]) + max(r[1] - y, 0, y - r[3]) for r in HUDp.values())
TEST = {}
for name, (f, pts) in EDGES.items():
    t = {'measured': f, 'backgroundStepAcrossEdge': None, 'mesh': {}, 'hud': {}, 'depth': {}}
    if name.startswith('A'):
        above = [(x, y) for x, y in pts]; t['backgroundStepAcrossEdge'] = 'not separable (the flow is on one side); background above is the same golden card on both sides of the patch corner'
        for lab, hit in (('FX at world origin (spawn default)', hit0), ('FX at the vessel root (0, 0, 98.5)', hit1)):
            r = [y - top_of(hit, int(x)) for x, y in pts if top_of(hit, int(x)) is not None]
            t['mesh'][lab] = {'silhouetteToEdgePx': {'mean': round(float(np.mean(r)), 1), 'min': int(min(r)), 'max': int(max(r))}, 'parallel': 'slope of the projected silhouette %.4f vs measured %.4f' % (np.polyfit([x for x, y in pts if top_of(hit, int(x)) is not None], [top_of(hit, int(x)) for x, y in pts if top_of(hit, int(x)) is not None], 1)[0], f['k'])}
    else:
        side = 'h'; t['backgroundStepAcrossEdge'] = {'insideFlowRows': bg_step(pts, 'h')}
        if name.startswith('B'): t['backgroundStepAcrossEdge']['aboveFlowRows(y 20-110)'] = bg_step([(971.5, y) for y in range(20, 111, 10)], 'h')
        if name.startswith('C'): t['backgroundStepAcrossEdge']['note'] = 'black zone on the left, cloud planet with the flow on the right: the background changes at the same line as the effect'
        for lab, cov, hit in (('FX at world origin (spawn default)', cov0, hit0), ('FX at the vessel root (0, 0, 98.5)', cov1, hit1)):
            both = [(bool(hit[int(y), int(x) - 8]), bool(hit[int(y), min(1919, int(x) + 8)]), round(float(cov[int(y), int(x) - 8]), 2), round(float(cov[int(y), min(1919, int(x) + 8)]), 2)) for x, y in pts]
            t['mesh'][lab] = {'sheathCoversBothSides': all(a and b for a, b, _, _ in both), 'fadeBLeftRight': [both[0][2], both[0][3], both[-1][2], both[-1][3]]}
    t['hud'] = {'nearestVisiblePanelMaskPx': int(min(hud_dist(x, y) for x, y in pts)), 'pointsInsideOrWithin10PxOfAPanelMask': int(sum(hud_dist(x, y) <= 10 for x, y in pts)), 'points': len(pts), 'visiblePanelsPadded': HUDp}
    if name.startswith('C'): t['blackZone'] = {'lumaMedianBetweenBandC(rows 230-280)': round(float(np.median(Lm[230:281, 1000:1300])), 2), 'note': 'pure black between B and C; the effect is absent there although the sheath covers it'}
    t['depth'] = 'not recorded in Route527: SceneDepth at the edge pixels and the opaque primitive under them are unknown'
    TEST[name] = t
RES['edges'] = TEST; RES['hudPanelsMeasuredFromFrame'] = {'boxesPx': HUD, 'tolerancePx': 4, 'maskRule': 'FlightEffectMasks pads each visible panel / panel_solid / toast SBorder by 6 px; more than 8 -> whole screen (WayfarerClientHUD.cpp 170-185)'}
RES['vesselRootWorld'] = {'value': [0, 0, 98.5], 'evidence': 'cockpit camera X=842 Z=318.5 = ship cm (842, 0, 220) + 98.5; the quantum-exterior camera is 3100 cm (Character.h Distance) from (0, 0, 198.5) = root + orbit Center (0, 0, 100), pitch / yaw reproduce the recorded rotation',
                       'orbitDistanceCm': round(float(np.linalg.norm(np.array([-418.193, -2468.894, 2025.978]) - [0, 0, 198.5])), 2)}
# analysis image 2: the frame with the three measured edges labelled and the two projected sheath silhouettes
im2 = Image.fromarray(img.astype(np.uint8)); d2 = ImageDraw.Draw(im2)
for hit, colr in ((hit0, (80, 160, 255)), (hit1, (255, 120, 220))):
    tops = [(x, top_of(hit, x)) for x in range(0, 1920, 8) if top_of(hit, x) is not None and top_of(hit, x) > 0]; d2.line(tops, fill=colr, width=3)
for (name, (f, pts)), colr, lab in zip(EDGES.items(), ((255, 230, 0), (255, 60, 60), (60, 255, 120)), 'ABC'):
    for x, y in pts: d2.ellipse([x - 4, y - 4, x + 4, y + 4], outline=colr, width=2)
    x, y = pts[len(pts) // 2]; d2.rectangle([x + 10, y - 22, x + 40, y + 6], fill=(0, 0, 0)); d2.text((x + 18, y - 18), lab, fill=colr)
for k, r in HUDp.items(): d2.rectangle(r, outline=(255, 255, 255), width=1)
im2.save(os.path.join(OUT, 'F03_quantum-exterior_edges.png'))
json.dump(RES, open(os.path.join(OUT, 'projection.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in TEST.items(): print('EDGE', k, json.dumps({kk: vv for kk, vv in v.items() if kk != 'hud'}, ensure_ascii=False)[:900], 'hud', {kk: vv for kk, vv in v['hud'].items() if kk != 'visiblePanelsPadded'})
print('ROOT', RES['vesselRootWorld']['orbitDistanceCm'])
r = RES['frames']['quantum-exterior.png']['rows']
print('BOUNDS', RES['boundsCheck']['maxAbsErrorCm'], 'FADE', RES['sheathFade'], 'OPEN', RES['sheathOpenEdges'])
for k, v in r.items(): print(k, {kk: vv for kk, vv in v.items() if kk not in ('verticalEdgeSamples', 'topEdgeSamples')}); print('  vert', [(s['px'][1], s['sheathCovered'], s['sheathFadeB']) for s in v['verticalEdgeSamples']]); print('  top', [(s['px'], s['sheathCovered'], s['sheathFadeB']) for s in v['topEdgeSamples']])
