# ART-WORLD-06 relay restoration candidate-p0 (Claude, MAIN435): build step, numpy / PIL only. One piece: the restored state of the torn array panel that
# stands at silent_relay/004. Reads frozen packages, writes only into <work dir>.
#   geometry    piece-local Unreal centimetres, the pivot, axes and bounds of SM_W04_Relay_TornPanel. The two frame bars of the torn panel are kept as they
#               are (same boxes); the plate is completed to the full 31 x 60 m; a right and a top bar close the frame; a 4 x 8 grid of bars makes it read
#               as an array. UV0 = the frozen 4 m box projection of the source piece.
#   backup      silhouettes of the damaged and the restored panel from the approach axis at 200 / 800 / 2000 m (projection only, no render)
# Usage: python w10_build.py <游戏 root> <work dir>
import sys, os, json, hashlib, math, time
import numpy as np
from PIL import Image, ImageDraw
G, WORK = sys.argv[1:3]; sys.dont_write_bytecode = True; gp = lambda rel: os.path.join(G, rel.replace('/', os.sep)); GA = 'Starship-Interior/artifacts/gameplay-art/'
W04 = GA + 'ART-WORLD-04-outer-belt-v1/staging-p0'; KIT = GA + 'ART-WORLD-05-station-interior-v1/candidate-service-p1/source'; LIB = GA + 'ART-WORLD-05-station-interior-v1/staging-p0/source'; CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-06-relay-restoration-main435.json'
sys.path.insert(0, gp(KIT)); sys.path.insert(1, gp(LIB))
from w09_kit import Part
import w05_fbx, w04_geom as GE
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); r3 = lambda a: [round(float(x), 3) for x in np.asarray(a).ravel()]
T0 = time.time(); CON = jl(gp(CONP)); ASM = jl(gp(W04 + '/data/assembly.json'))['sites']['silent_relay']; INST = CON['instance']; M = CON['main']; NAME = M['mesh']; PNL, DRK = M['slots']
for d in ('npz', 'data', 'frames'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
def piece():
    p = Part(NAME, [PNL, DRK]); L = 'legacy'
    p.box((-1600, -45, -3050), (1600, 45, -2950), DRK, L, 'bottom frame bar (as on the torn panel)'); p.box((-1603, -40, -3040), (-1503, 40, 3040), DRK, L, 'left frame bar (as on the torn panel)')
    p.box((-1550, -30, -3000), (1550, 30, 3000), PNL, L, 'array plate, complete: the torn panel had it up to z 1200 and a strip beside the left bar above')
    p.box((1502, -40.5, -3038), (1599, 40.5, 3038), DRK, L, 'right frame bar (new)'); p.box((-1601, -44, 2942), (1598, 44, 3039.5), DRK, L, 'top frame bar (new)')
    for x in (-775, 0, 775): p.box((x - 30, -36, -2952), (x + 30, 36, 2944), DRK, L, 'vertical grid bar')
    for z in (-2250, -1500, -750, 0, 750, 1500, 2250): p.box((-1505, -34, z - 30), (1504, 34, z + 30), DRK, L, 'horizontal grid bar')
    return p
P = piece(); V, F, S, UV, PI = P.arrays(); np.savez(os.path.join(WORK, 'npz', NAME + '.npz'), V=V, F=F, S=S, UV=UV); L = V[:, [1, 0, 2]][F]; got = np.array([L.reshape(-1, 3).min(0), L.reshape(-1, 3).max(0)]); bd = float(np.abs(got - np.array(M['boundsPieceLocalUeCm'], float)).max())
old = w05_fbx.read(gp(W04 + '/fbx/SM_W04_Relay_TornPanel.fbx'))['localUe']; site_new, site_old = w05_fbx.place(L, INST), w05_fbx.place(old, INST)
# ---- the site around it: unique pieces as triangles, reused WORLD-02 units by their bounds
tri, owner = [], []
for e in ASM['instances']:
    T = site_new if e['id'] == INST['id'] else w05_fbx.place(w05_fbx.read(gp(W04 + '/' + e['fbx']))['localUe'], e); tri.append(T); owner += [e['id'] + ' ' + e['piece'] if e['id'] != INST['id'] else INST['id'] + ' ' + NAME] * len(T)
T = np.concatenate(tri); own = np.array(owner, object); cop = GE.coplanar_pairs(T / 100.0, owner=owner)
FILL = {'minUeCm': r3(np.array(INST['locationUeCm']) + [-300, -45, 1200]), 'maxUeCm': r3(np.array(INST['locationUeCm']) + [1600, 45, 3040])}; others = ~np.array([o.startswith(INST['id'] + ' ') for o in owner])
hit_tri = sorted(set(own[others][GE.tri_box_hits(T[others], FILL['minUeCm'], FILL['maxUeCm'])].tolist())); lo, hi = np.array(FILL['minUeCm']), np.array(FILL['maxUeCm'])
hit_reuse = [e['id'] + ' ' + e['unit'] for e in ASM['reuse'] if (np.array(e['boundsUeCm'][0]) <= hi).all() and (np.array(e['boundsUeCm'][1]) >= lo).all()]
KEEP = {'approach': [[-50000, -4500, -500], [50000, 4500, 3500]], 'pad': [[-7000, -6000, -185], [7000, 6000, 3500]]}; route = {k: int(GE.tri_box_hits(site_new, v[0], v[1]).sum()) for k, v in KEEP.items()}
ok = len(F) <= M['maxTriangles'] and bd <= M['boundsToleranceCm'] and len(GE.ue_drops(L)) == 0 and not cop and not hit_tri and not hit_reuse and not any(route.values())
print('%s  tris %d / %d (torn panel %d) | prims %d | bounds diff %.4f | coplanar %d | other parts in the filled region: %s %s | keep-clear hits %s | %s' % (NAME, len(F), M['maxTriangles'], len(old), len(P.prims), bd, len(cop), hit_tri, hit_reuse, route, 'ok' if ok else 'FAIL'))
for h in cop[:10]: print('   coplanar', h)
# ---- backup: silhouettes from the approach axis (site X axis, Y 0, Z 1500 = the height of the gate beacons), looking at the panel centre
FOV = 62.0; W_, H_ = 1280, 720; C = np.array(INST['locationUeCm'], float); f = (W_ / 2) / math.tan(math.radians(FOV / 2)); sil = []; cells = []
def project(Tw, eye):
    fw = C - eye; fw /= np.linalg.norm(fw); rt = np.cross([0, 0, 1.0], fw); rt /= np.linalg.norm(rt); up = np.cross(fw, rt); d = Tw - eye; z = d @ fw; return np.stack([W_ / 2 + f * (d @ rt) / z, H_ / 2 - f * (d @ up) / z], -1)
def mask(Tw, eye):
    im = Image.new('L', (W_, H_), 0); dr = ImageDraw.Draw(im)
    for t in project(Tw, eye): dr.polygon([tuple(p) for p in t], fill=255)
    return np.asarray(im) > 0
for dist in (200, 800, 2000):
    off = np.array([0.0, -C[1], 1500.0 - C[2]]); dx = math.sqrt((dist * 100.0) ** 2 - off[1] ** 2 - off[2] ** 2); eye = np.array([C[0] - dx, 0.0, 1500.0]); row = {'distanceM': dist, 'eyeUeCm': r3(eye), 'targetUeCm': r3(C), 'fovH': FOV}; pair = []
    for tag, Tw in (('damaged', site_old), ('restored', site_new)):
        m = mask(Tw, eye); ys, xs = np.nonzero(m); row[tag] = {'pixels': int(m.sum()), 'boxPx': [int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)] if m.any() else [0, 0]}; pair.append((m, xs, ys))
    row['pixelRatioRestoredToDamaged'] = round(row['restored']['pixels'] / max(row['damaged']['pixels'], 1), 3); sil.append(row)
    x0, x1, y0, y1 = pair[1][1].min(), pair[1][1].max(), pair[1][2].min(), pair[1][2].max(); cx, cy = (x0 + x1) // 2, (y0 + y1) // 2; h = max(24, int(max(x1 - x0, y1 - y0) * 0.7))
    for m, _, _ in pair:
        crop = Image.fromarray((m * 255).astype(np.uint8)).crop((cx - h, cy - h, cx + h, cy + h)).resize((300, 300), Image.NEAREST); cells.append((crop, 2 * h))
sheet = Image.new('RGB', (2 * 300 + 30, 3 * 300 + 40), (18, 20, 24))
for i, (c, win) in enumerate(cells): sheet.paste(Image.merge('RGB', [c.point(lambda v: 60 + v * 150 // 255)] * 3), (10 + (i % 2) * 310, 10 + (i // 2) * 310))
sheet.save(os.path.join(WORK, 'frames', 'W06P0_silhouettes.png'), optimize=True)
json.dump({'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'piece': NAME, 'triangles': int(len(F)), 'trianglesMax': M['maxTriangles'], 'trianglesOfTheTornPanel': int(len(old)), 'slots': P.slots, 'boundsPieceLocalUeCm': [r3(got[0]), r3(got[1])], 'boundsMaxDiffCm': round(bd, 6),
           'primitives': [{'label': pr['label'], 'slot': P.slots[pr['slot']], 'triangles': int(len(pr['F']))} for pr in P.prims], 'coplanarOverlaps': len(cop), 'filledRegionUeCm': FILL, 'otherPartsInTheFilledRegion': hit_tri + hit_reuse, 'keepClearHits': route,
           'silhouettes': {'what': 'filled projection of the panel alone at 1280 x 720, eye on the approach axis (site Y 0, Z 1500) at the stated straight distance from the panel centre; no lighting, no other part. The sheet frames/W06P0_silhouettes.png shows damaged (left) and restored (right) for 200, 800 and 2000 m, each row enlarged to the same cell (nearest pixel)',
                           'sheetWindowPx': [c[1] for c in cells[::2]], 'rows': sil}, 'passed': bool(ok), 'seconds': round(time.time() - T0, 1)}, open(os.path.join(WORK, 'data', 'build.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for r in sil: print('  %4d m  damaged %6d px %s | restored %6d px %s | x%.2f' % (r['distanceM'], r['damaged']['pixels'], r['damaged']['boxPx'], r['restored']['pixels'], r['restored']['boxPx'], r['pixelRatioRestoredToDamaged']))
print('W10_BUILD', 'OK' if ok else 'FAILED', round(time.time() - T0, 1)); sys.exit(0 if ok else 1)
