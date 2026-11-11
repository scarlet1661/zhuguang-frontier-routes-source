# ART-SHIP-C03 windshield aperture candidate-p4-windshield (Claude, MAIN459): checks from the two exported FBX files read raw, the data files,
# and the two paired CPU images (before | after) put together from the four small renders.
# Usage: python p4_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw; from tri_kit import tri_of, pt_tri, seg_seg
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = jl(os.path.join(W, 'p4.json')); BR = jl(os.path.join(W, 'build-report.json')); CT = jl(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-windshield-main459.json')); L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json'))
P3R = os.path.join(SHIP, 'candidate-p3-cockpit-r1'); PRED = {'SM_C03_Hull': os.path.join(SHIP, 'candidate-p1-mechanisms', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_Interior': os.path.join(P3R, 'fbx', 'SM_C03_Interior.fbx')}; RU = jl(os.path.join(P3R, 'data', 'reuse.json')); GP = jl(os.path.join(P3R, 'reports', 'geometry-p3.json'))
res = {}; errors = []; notes = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False, default=str)[:700] if info is not None else ''))
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
def load(path, f): M = fbx_raw.model_mesh(path, f); M['U'] = [(x, -y, z) for x, y, z in M['vertices']]; M['tris'] = sum(len(p) - 2 for p in M['polygons']); return M
def to_surface(P, T):
    P = np.array(P, float); worst = 0.0
    for k in range(0, len(P), 150):
        p = P[k:k + 150, None, :]; d = pt_tri(p, T[None])
        for i in range(3): d = np.minimum(d, seg_seg(p, p, T[None, :, i], T[None, :, (i + 1) % 3]))
        worst = max(worst, float(d.min(1).max()))
    return worst
REG = lambda v: 840 <= v[0] <= 995 and v[2] >= 100                             # the windscreen region: between the two brows, above the console
GEO = {}; added = 0; DIFF = {}; NEW = {}; OLD = {}
for f in ('SM_C03_Hull', 'SM_C03_Interior'):
    path = os.path.join(W, 'fbx', f + '.fbx'); M = load(path, f); O = load(PRED[f], f); NEW[f], OLD[f] = M, O; top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
    usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
    lo = [round(min(v[i] for v in M['U']), 2) for i in range(3)]; hi = [round(max(v[i] for v in M['U']), 2) for i in range(3)]; olo = [round(min(v[i] for v in O['U']), 2) for i in range(3)]; ohi = [round(max(v[i] for v in O['U']), 2) for i in range(3)]
    check('A %s: one model at the ship origin (Lcl Translation 0, Rotation 0,0,180, scale 1, unit scale 1), no texture, two UV channels; material names and their order as in the file it replaces %s' % (f, M['materials']),
          len(fbx_raw.find(objs, 'Model')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1] and len(M['uvs']) == 2 and M['materials'] == O['materials'], [usf, rot, tr, sc, M['materials'], O['materials']])
    check('A %s: bounding box unchanged (outer outline kept)' % f, lo == olo and hi == ohi, [lo, hi, olo, ohi])
    fk = lambda Mx, poly: tuple(sorted((round(Mx['U'][i][0], 2), round(Mx['U'][i][1], 2), round(Mx['U'][i][2], 2)) for i in poly)); cn = Counter(fk(M, p) for p in M['polygons']); co = Counter(fk(O, p) for p in O['polygons']); gone = list((co - cn).elements()); came = list((cn - co).elements())
    check('B %s: differs from the file it replaces only in the windscreen region: %d faces removed, %d added, all between X 840 and 995 above Z 100; every other face identical' % (f, len(gone), len(came)), len(gone) == {'SM_C03_Hull': 54, 'SM_C03_Interior': 30}[f] and len(came) == {'SM_C03_Hull': 120, 'SM_C03_Interior': 132}[f] and all(REG(v) for fc in gone + came for v in fc), [len(gone), len(came)])
    To = tri_of(O['U'], O['polygons']); To = To[(To[..., 0].max(1) > 835) & (To[..., 2].max(1) > 95)]; pts = sorted({v for fc in came for v in fc})
    if f == 'SM_C03_Hull': d = to_surface(pts, To); check('C %s: every new vertex lies on the old loft surface to within the twist of its quads (largest distance %.3f cm from the old quads split along one diagonal; limit 0.25): the skin is opened, not moved' % (f, d), d < 0.25, d); notes.append('the loft quads are slightly twisted; new vertices are taken on the bilinear surface of each old quad, which lies up to %.2f cm (hull) from that quad split into two triangles' % d)
    else: HT = tri_of(OLD['SM_C03_Hull']['U'], OLD['SM_C03_Hull']['polygons']); HT = HT[(HT[..., 0].max(1) > 835) & (HT[..., 2].max(1) > 95)]; d = to_surface(pts, np.concatenate([To, HT])); check('C %s: every new vertex lies on the old liner surface or, for the reveal walls, on the old hull surface, to within the twist of their quads (largest distance %.3f cm; limit 0.25)' % (f, d), d < 0.25, d)
    dt = M['tris'] - O['tris']; added += dt; DIFF[f] = {'facesRemoved': len(gone), 'facesAdded': len(came), 'trianglesBefore': O['tris'], 'trianglesAfter': M['tris'], 'trianglesAdded': dt, 'regionUECm': {'min': [round(min(v[i] for fc in gone + came for v in fc), 1) for i in range(3)], 'max': [round(max(v[i] for fc in gone + came for v in fc), 1) for i in range(3)]}}
    GEO[f] = {'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': M['tris'], 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}}
check('B added triangles: %d in all (hull %d, interior %d; limit %d); no texture, no collision output' % (added, DIFF['SM_C03_Hull']['trianglesAdded'], DIFF['SM_C03_Interior']['trianglesAdded'], CT['addedTriangleLimit']), added == D['addedTriangles']['total'] <= CT['addedTriangleLimit'], DIFF)
# the opening is the pane footprint
ap = D['aperture']; bad = []
for j in ap['bands']:
    P = np.array([v for p in L0['pieces'] if p['file'] == 'SM_C03_Glass' and p['name'].startswith('pane_%d_' % j) for v in p['V']]); o = ap['openingsUECm'][str(j)]
    if abs(P[:, 0].min() - o['min'][0]) > 0.11 or abs(P[:, 0].max() - o['max'][0]) > 0.11 or max(abs(P[:, k].min() - o['min'][k]) for k in (1, 2)) > 4.0 or max(abs(P[:, k].max() - o['max'][k]) for k in (1, 2)) > 4.0: bad.append((j, o, P.min(0).tolist(), P.max(0).tolist()))
check('C the six openings are the footprints of the existing panes: same extent along the ship (X %.0f..%.0f) and the same span across each band (the glass lies 1.2 to 3 cm outside the skin); glass file untouched' % (ap['ueX'][0], ap['ueX'][1]), not bad and sha(CT['sourceGlass']['path']) == CT['sourceGlass']['sha256'], bad)
same = all(a == b for a, b in zip([p for p in D['hullPieces'] if not p['name'].startswith('hull_shell')], [p for p in jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json'))['hull']['pieces'] if not p['name'].startswith('hull_shell')]))
check('C brows, mullions and every other hull piece but the loft skin are the frozen pieces; in the interior only inner_liner changes and windshield_reveal is added (seat, console, screens, stairs untouched)', same and [p['name'] for p in D['interiorPieces']][-1] == 'windshield_reveal' and sum(1 for p in D['interiorPieces'] if p['name'].startswith('instrument_')) == 7)
# ---------------- D. glass-ray coverage
COV = BR['glassRayCoverage']; skins = ('hull shell', 'inner liner')
for yaw, c in COV.items():
    a, b = c['after'], c['before']; struct = {k: v for k, v in a['blockedBy'].items()}
    check('D head yaw %s: of %d rays that meet a pane, 0 were clear before (hull skin %d, liner skin %d); after, %d are clear (%.1f%%) and none is blocked by hull skin or liner skin' % (yaw, c['raysMeetingGlass'], b['blockedBy'].get('hull shell', 0), b['blockedBy'].get('inner liner', 0), a['clear'], 100 * a['clearFractionOfGlassRays']),
          b['clear'] == 0 and all(k not in a['blockedBy'] for k in skins) and a['clear'] + sum(a['blockedBy'].values()) == c['raysMeetingGlass'] and a['clearFractionOfGlassRays'] > 0.85, [a, b])
    notes.append('head yaw %s, what still stands before the glass (normal structure, listed apart): %s' % (yaw, ', '.join('%s %d rays (%.1f%%)' % (k, v, 100 * v / c['raysMeetingGlass']) for k, v in struct.items()) or 'nothing'))
# ---------------- E. backup: boarding stair treads
S = D['stairFeasibility']; fit = S['onThePitchLine']['fits']; tooth = S['fixedTreadNeeds']['toothHeightAboveTheWalkingFaceCm']
check('E stair treads on the pitch line: %d risers of %.2f cm (limit 20) with a going of %.2f cm (limit 25) divide the %.0f cm rise at %.0f degrees; the neighbouring counts fail' % (fit['risers'], fit['riserCm'], fit['goingCm'], S['existing']['riseSillToGroundCm'], S['existing']['pitchDeg']),
      fit['riserCm'] <= 20 and fit['goingCm'] >= 25 and abs(fit['risers'] * fit['riserCm'] - S['existing']['riseSillToGroundCm']) < 0.1 and sum(c['riserOk'] and c['goingOk'] for c in S['onThePitchLine']['candidates']) == 1 and abs(fit['riserCm'] / math.tan(math.radians(S['existing']['pitchDeg'])) - fit['goingCm']) < 0.01)
check('E stair treads inside the original envelope: NOT possible as fixed treads (they stand %.1f cm proud of each walking face; the closed bounds leave 0, and the lower flight is a drawer %.1f cm under the upper face). Reported, no mesh built' % (tooth, -S['deployedSectionAcrossTheFlights']['stepBetweenTheTwoWalkingFacesCm']),
      S['conclusion']['insideTheOriginalEnvelope'] is False and abs(tooth - fit['riserCm'] * math.cos(math.radians(38))) < 0.01 and len(S['conclusion']['conflicts']) == 3)
# ---------------- paired images
def font(n):
    for fn in ('msyh.ttc', 'simhei.ttf', 'arial.ttf'):
        try: return ImageFont.truetype('C:/Windows/Fonts/' + fn, n)
        except Exception: pass
    return ImageFont.load_default()
os.makedirs(os.path.join(W, 'views'), exist_ok=True)
for tag, title, out in (('yaw0', '飞行员相机正视（偏航 0）', 'pair-1-forward.png'), ('yaw-30.5', '飞行员相机向左转头（偏航 −30.5）', 'pair-2-head-left.png')):
    im = Image.new('RGB', (1600, 540), '#14232d'); dr = ImageDraw.Draw(im); a = Image.open(os.path.join(W, 'tmp-renders', tag + '-before.png')).convert('RGB'); b = Image.open(os.path.join(W, 'tmp-renders', tag + '-after.png')).convert('RGB'); assert a.size == b.size == (800, 450)
    im.paste(a, (0, 90)); im.paste(b, (800, 90)); dr.line([(800, 90), (800, 540)], fill='#14232d', width=4); c = COV['0' if tag == 'yaw0' else '-30.5']
    dr.text((24, 14), title + '  ·  CPU 检视图，所有面按双面绘制，不是引擎画面', font=font(24), fill='#e7eef0'); dr.text((24, 52), '开口前：玻璃 0%% 通透（船壳 %d、内衬 %d 条视线）' % (c['before']['blockedBy'].get('hull shell', 0), c['before']['blockedBy'].get('inner liner', 0)), font=font(20), fill='#a7bec8')
    dr.text((824, 52), '开口后：玻璃 %.1f%% 通透；船壳蒙皮和内衬蒙皮 0 条' % (100 * c['after']['clearFractionOfGlassRays']), font=font(20), fill='#a7bec8'); im.save(os.path.join(W, 'views', out))
# ---------------- data files
whole = GP['wholeShipTriangles'] + added
reused = [r for r in RU['reusedByPath'] if not r['path'].endswith('/SM_C03_Hull.fbx')]
for r in reused: assert sha(os.path.join(ROOT, r['path'].replace('/', os.sep))) == r['sha256'], r['path']
check('reuse map: %d unchanged files by path and SHA, two replaced (SM_C03_Hull of candidate-p1-mechanisms, SM_C03_Interior of candidate-p3-cockpit-r1); triangles add up to the whole ship %d (limit 25000)' % (len(reused), whole), len(reused) == 42 and sum(r.get('triangles', 0) for r in reused) + sum(g['triangles'] for g in GEO.values()) == whole <= 25000, [len(reused), whole, sum(r.get('triangles', 0) for r in reused) + sum(g['triangles'] for g in GEO.values())])
jd({'schema': 'c03-reuse-p4/1', 'previous': D['previous'], 'replacedHere': [{'file': f, 'replaces': os.path.relpath(PRED[f], SHIP).replace(os.sep, '/'), 'oldSha256': sha(PRED[f]), 'newSha256': GEO[f]['sha256'], **DIFF[f]} for f in GEO], 'reusedByPath': reused,
    'dataStillValid': ['candidate-p3-cockpit-r1/data/surface-bindings.json', 'candidate-p2-lift-support-r1/data/robot-contact-sites.json', 'candidate-p1-mechanisms/data/mechanisms-p1.json', 'staging-p0/data/mechanisms.json'], 'collisionOutput': False}, os.path.join(W, 'data', 'reuse.json'))
jd({'schema': 'c03-windshield-aperture/1', 'units': 'UE cm', 'aperture': ap, 'addedTriangles': D['addedTriangles'], 'localDiff': DIFF, 'reveal': {'piece': 'SM_C03_Interior / windshield_reveal', 'slot': 'mat_0028 (the liner slot)', 'quads': ap['revealQuads'], 'depthCm': ap['revealDepthCm'], 'faces': 'toward the inside of each opening; aft end and both sides of every pane, as far forward as the liner goes (X 925)'}}, os.path.join(W, 'data', 'aperture.json'))
jd({'schema': 'c03-stair-tread-feasibility/1', **S}, os.path.join(W, 'data', 'stair-tread-feasibility.json'))
jd({'schema': 'c03-glass-ray-coverage/1', 'camera': D['camera'], 'method': BR['coverageMethod'], 'perHeadYaw': COV, 'reading': "clear = nothing opaque before the pane on that ray. 'hull shell' and 'inner liner' are the two skins that were opened; kept border strips, reveal walls, brows, mullions and the cockpit screens are normal structure and are listed apart"}, os.path.join(W, 'reports', 'glass-ray-coverage.json'))
jd({'files': GEO, 'addedTriangles': added, 'wholeShipTriangles': whole, 'wholeShipTrianglesBefore': GP['wholeShipTriangles'], 'triangleLimit': 25000}, os.path.join(W, 'reports', 'geometry-p4.json'))
jd({'passed': sum(res.values()), 'total': len(res), 'checks': res, 'errors': errors, 'notes': notes}, os.path.join(W, 'reports', 'check-p4.json'))
print('P4_CHECK %d/%d | added tris %d | whole ship %d' % (sum(res.values()), len(res), added, whole))
for e_ in errors: print('  ', e_)
for n in notes: print('   note:', n)
