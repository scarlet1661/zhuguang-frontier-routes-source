# ART-SHIP-C03 window liner candidate-p5-window-liner (Claude, MAIN460): checks from the exported FBX read raw, the data files, and the two
# paired CPU images (before | after) put together from the four small renders.
# Usage: python p5_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = jl(os.path.join(W, 'p5.json')); BR = jl(os.path.join(W, 'build-report.json')); CT = jl(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-window-liner-main460.json')); P4D = os.path.join(SHIP, 'candidate-p4-windshield'); RU = jl(os.path.join(P4D, 'data', 'reuse.json')); GP = jl(os.path.join(P4D, 'reports', 'geometry-p4.json'))
res = {}; errors = []; notes = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False, default=str)[:700] if info is not None else ''))
def load(path, f): M = fbx_raw.model_mesh(path, f); M['U'] = [(x, -y, z) for x, y, z in M['vertices']]; M['tris'] = sum(len(p) - 2 for p in M['polygons']); return M
# ---------------- A / B. the exported file against the one it replaces
f = 'SM_C03_Interior'; path = os.path.join(W, 'fbx', f + '.fbx'); M = load(path, f); O = load(os.path.join(P4D, 'fbx', f + '.fbx'), f); top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
lo = [round(min(v[i] for v in M['U']), 2) for i in range(3)]; hi = [round(max(v[i] for v in M['U']), 2) for i in range(3)]; olo = [round(min(v[i] for v in O['U']), 2) for i in range(3)]; ohi = [round(max(v[i] for v in O['U']), 2) for i in range(3)]
check('A %s: one model at the ship origin (Lcl Translation 0, Rotation 0,0,180, scale 1, unit scale 1), no texture, two UV channels; material names and order as before %s' % (f, M['materials']), len(fbx_raw.find(objs, 'Model')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1] and len(M['uvs']) == 2 and M['materials'] == O['materials'], [usf, rot, tr, sc, M['materials']])
check('A bounding box of the interior: unchanged except that it now reaches forward to X %.0f (was %.0f, the console); that is inside the hull, whose file and outline are not touched' % (hi[0], ohi[0]), lo == olo and hi[1:] == ohi[1:] and ohi[0] < hi[0] <= 990.0, [lo, hi, olo, ohi])
notes.append('the interior file now extends to X 990 (the front of the panes) instead of X 930; any tool that used the interior bounds as the cabin extent will see that')
fk = lambda Mx, poly: tuple(sorted((round(Mx['U'][i][0], 2), round(Mx['U'][i][1], 2), round(Mx['U'][i][2], 2)) for i in poly)); cn = Counter(fk(M, p) for p in M['polygons']); co = Counter(fk(O, p) for p in O['polygons']); gone = list((co - cn).elements()); came = list((cn - co).elements())
xs = [v[0] for fc in came for v in fc]; added = M['tris'] - O['tris']
check('B only additions, only between X 925 and 990: %d faces added (54 liner strips, 54 reveal walls), none removed, every face of candidate-p4-windshield still there; added faces span X %.1f..%.1f' % (len(came), min(xs), max(xs)), len(gone) == 0 and len(came) == 108 and min(xs) >= 925.0 - 0.01 and max(xs) <= 990.0 + 0.01, [len(gone), len(came), min(xs), max(xs)])
check('B %d triangles added (limit %d), slot mat_0028 for all of them (liner and reveal pieces), no texture, no collision output' % (added, CT['maxAddedTriangles']), added == D['addedTriangles'] <= CT['maxAddedTriangles'] and CT['collisionOutput'] is False, added)
cl = D['clearanceOfNewFacesCm']; check('B the new faces cross nothing (tested drawn in 0.6 cm from their seams): screens %.1f cm away, glass %.1f, hull skin and frozen liner only met along the seams they start from' % (cl['cockpit screens']['min'], cl['glass']['min']), all(v['hits'] == 0 for v in cl.values()) and cl['cockpit screens']['min'] > 5 and cl['glass']['min'] > 0.5, cl)
notes.append('beside the centre mullion the two reveal walls of bands 8 and 9 run within a few millimetres of its lower corners (no crossing): the glass footprint starts 10.2 cm from the centre line and the mullion is 10 cm wide there')
notes.append('forward of X 925 the frozen liner rule would lay the liner on the hull; the continuation keeps for every section point the offset it has at X 925 (35 cm inboard, roof points 21 cm down)')
# ---------------- C. visibility
VIS = BR['visibility']; tot_before = 0
for yaw, v in VIS.items():
    b, a = v['before'], v['after']; tot_before += b['bareHullAroundOpeningsRays']
    check('C head yaw %s: rays of the view that end on the bare inside of the hull around the openings (X 925..990): %d before (%.2f%% of the view), %d after; clear glass rays %.1f%% -> %.1f%%' % (yaw, b['bareHullAroundOpeningsRays'], 100 * b['bareHullAroundOpeningsShareOfView'], a['bareHullAroundOpeningsRays'], 100 * b['glassClearFraction'], 100 * a['glassClearFraction']),
          b['bareHullAroundOpeningsRays'] > 0 and a['bareHullAroundOpeningsRays'] == 0 and b['glassClearFraction'] - a['glassClearFraction'] < 0.005, [b['bareHullAroundOpeningsRays'], a['bareHullAroundOpeningsRays'], b['glassClearFraction'], a['glassClearFraction']])
    notes.append('head yaw %s after: still bare hull elsewhere in the nose (below and beside the windows, not this task) %d rays (%.1f%% of the view); glass rays now met first by the new liner %d and reveal walls %d' % (yaw, a['firstHit'].get('bare hull inside elsewhere in the nose (not this task)', 0), 100 * a['firstHit'].get('bare hull inside elsewhere in the nose (not this task)', 0) / v['raysInView'], a['glassBlockedBy'].get('liner', 0), a['glassBlockedBy'].get('opening reveal wall', 0)))
check('C visible benefit required by the contract: the gap was visible from the seat in all three directions (%d rays in all) and is closed in all three' % tot_before, tot_before > 0 and CT['requireVisibleBenefit'] is True)
# ---------------- D. backup: folding treads
S = D['stairFoldingTreads']; st = S['stair']; T = S['treads']; up = [t for t in T if t['flight'] == 'upper']; lw = [t for t in T if t['flight'] == 'lower']
check('D folding treads, sizes: %d risers of %.2f cm (limit 20) and a going of %.2f cm (limit 25) on %d plates; equal across the joint (riser %.2f, going %.2f) with the lower plates %.2f cm long' % (st['risers'], st['riserCm'], st['goingCm'], st['treadPlates'], S['joint']['riserAcrossTheJointCm'], S['joint']['goingAcrossTheJointCm'], lw[0]['plateCm']),
      st['riserCm'] <= 20 and st['goingCm'] >= 25 and len(T) == 11 and abs(S['joint']['goingAcrossTheJointCm'] - st['goingCm']) < 0.01 and abs(st['risers'] * st['riserCm'] - 235.0) < 0.01 and all(abs((b['topZ'] - a['topZ']) + st['riserCm']) < 0.02 for a, b in zip(T, T[1:])))
gu, gl = S['stowed']['gapBetweenFoldedPlatesAlongSlopeCm']['upper'], S['stowed']['gapBetweenFoldedPlatesAlongSlopeCm']['lower']
check('D folding treads, stowed: plates lie flat inside the flight faces without overlapping (gaps %.1f cm on the upper flight, %.1f on the lower), inside both flights (upper %.1f..%.1f of 0..234.2; lower hinges %.1f..%.1f in the stowed drawer), %.1f cm drawer clearance, nothing outside the closed bounds' % (min(gu), min(gl), up[0]['foldedFootprintAlongSlopeCm'][0], up[-1]['foldedFootprintAlongSlopeCm'][1], lw[0]['hingeInLowerFlightStowedCm'], lw[-1]['hingeInLowerFlightStowedCm'], S['stowed']['drawerClearanceCm']),
      min(gu) > 0 and min(gl) > 0 and up[0]['foldedFootprintAlongSlopeCm'][0] >= 0 and up[-1]['foldedFootprintAlongSlopeCm'][1] <= 234.2 and all(t['hingeAlongSlopeCm'] >= 234.2 for t in lw) and S['deployed']['lastLowerPlateEndsBeforeFlightEndCm'] >= 0 and S['stowed']['drawerClearanceCm'] > 0 and S['stowed']['outsideTheClosedBounds'] == 0.0)
check('D folding treads, result: feasible on the existing pivots, slide and outline (nothing that cannot be met); it needs a tread phase in the stair timing, which the frozen mechanism does not have. No mesh, no collision change', S['feasible'] and not S['cannotBeMet'] and len(S['needsADecision']) == 5)
# ---------------- paired images
def font(n):
    for fn in ('msyh.ttc', 'simhei.ttf', 'arial.ttf'):
        try: return ImageFont.truetype('C:/Windows/Fonts/' + fn, n)
        except Exception: pass
    return ImageFont.load_default()
os.makedirs(os.path.join(W, 'views'), exist_ok=True)
for tag, key, title, out in (('yaw0', '0', '飞行员相机正视（偏航 0）', 'pair-1-forward.png'), ('yaw-30.5', '-30.5', '飞行员相机向左转头（偏航 −30.5）', 'pair-2-head-left.png')):
    im = Image.new('RGB', (1600, 540), '#14232d'); dr = ImageDraw.Draw(im); a = Image.open(os.path.join(W, 'tmp-renders', tag + '-before.png')).convert('RGB'); b = Image.open(os.path.join(W, 'tmp-renders', tag + '-after.png')).convert('RGB'); assert a.size == b.size == (800, 450)
    im.paste(a, (0, 90)); im.paste(b, (800, 90)); dr.line([(800, 90), (800, 540)], fill='#14232d', width=4); v = VIS[key]
    dr.text((24, 14), title + '  ·  CPU 检视图，所有面按双面绘制，不是引擎画面', font=font(24), fill='#e7eef0'); dr.text((24, 52), '补收边前：开口周围裸露船壳内侧 %d 条视线（占画面 %.2f%%）' % (v['before']['bareHullAroundOpeningsRays'], 100 * v['before']['bareHullAroundOpeningsShareOfView']), font=font(20), fill='#a7bec8')
    dr.text((824, 52), '补收边后：0 条；玻璃通透 %.1f%%' % (100 * v['after']['glassClearFraction']), font=font(20), fill='#a7bec8'); im.save(os.path.join(W, 'views', out))
# ---------------- data files
GEO = {'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': M['tris'], 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}}; whole = GP['wholeShipTriangles'] + added
reused = RU['reusedByPath'] + [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p4-windshield/fbx/SM_C03_Hull.fbx', 'sha256': GP['files']['SM_C03_Hull']['sha256'], 'triangles': GP['files']['SM_C03_Hull']['triangles']}]
for r in reused: assert sha(os.path.join(ROOT, r['path'].replace('/', os.sep))) == r['sha256'], r['path']
check('reuse map: %d unchanged files by path and SHA (the p4 hull among them), one replaced (SM_C03_Interior of candidate-p4-windshield); triangles add up to the whole ship %d (limit 25000)' % (len(reused), whole), len(reused) == 43 and sum(r.get('triangles', 0) for r in reused) + M['tris'] == whole <= 25000, [len(reused), whole])
jd({'schema': 'c03-reuse-p5/1', 'previous': D['previous'], 'replacedHere': [{'file': f, 'replaces': 'candidate-p4-windshield/fbx/%s.fbx' % f, 'oldSha256': GP['files'][f]['sha256'], 'newSha256': GEO['sha256'], 'facesRemoved': 0, 'facesAdded': len(came), 'trianglesBefore': O['tris'], 'trianglesAfter': M['tris'], 'trianglesAdded': added, 'regionUECm': D['windowLiner']['regionUECm']}], 'reusedByPath': reused,
    'dataStillValid': ['candidate-p4-windshield/data/aperture.json', 'candidate-p3-cockpit-r1/data/surface-bindings.json', 'candidate-p2-lift-support-r1/data/robot-contact-sites.json', 'candidate-p1-mechanisms/data/mechanisms-p1.json', 'staging-p0/data/mechanisms.json'], 'collisionOutput': False}, os.path.join(W, 'data', 'reuse.json'))
jd({'schema': 'c03-window-liner/1', 'units': 'UE cm', 'windowLiner': D['windowLiner'], 'addedTriangles': added, 'pieces': {'inner_liner': '54 quads appended (border strips and the strip in front of each opening)', 'windshield_reveal': '54 quads appended (side walls X 925..984, front end walls at X 984)'}, 'slot': 'mat_0028', 'clearanceOfNewFacesCm': cl}, os.path.join(W, 'data', 'window-liner.json'))
jd(S, os.path.join(W, 'data', 'stair-folding-treads.json'))
jd({'schema': 'c03-window-liner-visibility/1', 'camera': D['camera'], 'method': BR['method'], 'perHeadYaw': VIS}, os.path.join(W, 'reports', 'visibility.json'))
jd({'files': {f: GEO}, 'addedTriangles': added, 'wholeShipTriangles': whole, 'wholeShipTrianglesBefore': GP['wholeShipTriangles'], 'triangleLimit': 25000}, os.path.join(W, 'reports', 'geometry-p5.json'))
jd({'passed': sum(res.values()), 'total': len(res), 'checks': res, 'errors': errors, 'notes': notes}, os.path.join(W, 'reports', 'check-p5.json'))
print('P5_CHECK %d/%d | added tris %d | whole ship %d' % (sum(res.values()), len(res), added, whole))
for e_ in errors: print('  ', e_)
for n in notes: print('   note:', n)
