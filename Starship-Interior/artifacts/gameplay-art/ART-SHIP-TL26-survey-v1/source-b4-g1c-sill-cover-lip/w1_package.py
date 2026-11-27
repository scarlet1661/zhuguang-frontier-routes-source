# ART-SHIP-TL26 TL26-BATCH-04 group 1c (Claude): package in <pkg>.building, SHA256SUMS, rename (freeze once); writes the sibling source directory and
# the handoff file. One new FBX: SM_TL26_BoardingSillLip. Both flights, the mechanism data and the collision set stay where they are.
# Usage: python w1_package.py <scratch dir> <work dir> <evidence dir>
import sys, os, json, hashlib, shutil, subprocess
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
S, WORK, EV = sys.argv[1:4]; j = os.path.join; jl = lambda p: json.load(open(p, encoding='utf-8')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'; NAME = 'candidate-b4-g1c-sill-cover-lip'; SRC = 'source-b4-g1c-sill-cover-lip'; HO = 'handoff-b4-g1c-sill-cover-lip.json'
PART, UPPER, LOWER, G1, G1A, G1B, BLEND = 'SM_TL26_BoardingSillLip', 'SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower', 'candidate-b4-g1-boarding-ramp', 'candidate-b4-g1a-ramp-touchdown', 'candidate-b4-g1b-ramp-reveal-clearance', 'TL26_batch04_group1c'
PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO); assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen package, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('data', 'fbx', 'blend', 'views', 'views/raw', 'source'): os.makedirs(j(BLD, *d.split('/')))
CK = jl(j(WORK, 'data', 'check.json')); GJ = jl(j(WORK, 'data', 'group.json')); assert CK['passed'] == CK['total'] and CK['info']['fbx'], 'checks'
FB = CK['info']['fbx']; fbx = j(WORK, 'fbx', PART + '.fbx'); KF = CK['info']['kept']['files']; assert sha(fbx) == FB['sha256'] and sha(j(ART, G1B, 'fbx', UPPER + '.fbx')) == KF['upperFlight']['sha256'] and sha(j(ART, G1, 'fbx', LOWER + '.fbx')) == KF['lowerFlight']['sha256']
BASES = {k: {'package': REL + k, 'sha256sums': sha(j(ART, k, 'SHA256SUMS.txt')), 'commit': v} for k, v in (('staging-p0', '17b844aa'), (G1, '2efd057f'), (G1A, '9d1cfcc1'), (G1B, '2068373d'))}
shutil.copy2(fbx, j(BLD, 'fbx', PART + '.fbx')); shutil.copy2(j(WORK, 'blend', BLEND + '.blend'), j(BLD, 'blend', BLEND + '.blend'))
for f in ('check.json', 'group.json', 'pieces.npz', 'build-report.json', 'see-out-pixels.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
ROLL = 'remove the part %s (delete or hide the one static mesh); nothing else was changed, the ship is then candidate-b4-g1b again' % PART
MOUNT = {'schema': 'tl26-mount/1', 'part': PART, 'file': 'fbx/%s.fbx' % PART, 'sha256': FB['sha256'], 'triangles': FB['triangles'], 'polygons': FB['polygons'], 'boundsUECm': FB['boundsUECm'], **{k: GJ['mount'][k] for k in ('parent', 'transformRows', 'convention', 'slot', 'collision')},
         'mechanism': 'none: the part does not move and is not a member of boarding_ramp', 'private': 'a part of this ship only (汐原「听澜」TL-26); it is not a shared or reusable asset', 'rollback': ROLL}
json.dump(MOUNT, open(j(BLD, 'data', 'mount.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
REP = {'schema': 'tl26-replacement/1', 'replace': [], 'add': [{'part': PART, 'file': 'fbx/%s.fbx' % PART, 'sha256': FB['sha256'], 'triangles': FB['triangles'], 'polygons': FB['polygons'], 'mount': 'data/mount.json (identity, static, rides with SM_TL26_Hull_Crew)', 'rollback': ROLL}],
       'unchanged': [{'part': UPPER, 'file': REL + G1B + '/fbx/%s.fbx' % UPPER, 'sha256': KF['upperFlight']['sha256']}, {'part': LOWER, 'file': REL + G1 + '/fbx/%s.fbx' % LOWER, 'sha256': KF['lowerFlight']['sha256']}],
       'slot': 'MI_TL26_Surface, UV0 UVMap + UV1, node and export settings as the upper flight file', 'mechanisms': 'not changed: staging-p0/data/mechanisms.json with the travel of ' + G1A + '/data/mechanism-proposal.json (extendCm 107.5)', 'collision': 'unchanged (86 boxes), none added for the lip',
       'shipTriangles': GJ['shipTriangles'], 'shipParts': GJ['shipParts']}
json.dump(REP, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for scr, args in (('w1_section.py', [WORK, j(BLD, 'views', 'B4_section_sill_lip.png')]), ('w1_pixels.py', [EV, WORK, j(BLD, 'views')])):
    r = subprocess.run([sys.executable, '-B', j(S, scr)] + args, capture_output=True, text=True, encoding='utf-8', errors='replace'); assert r.returncode == 0, r.stderr; print(r.stdout.strip())
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 21); RAW = j(WORK, 'views', 'raw'); REN = []; BAR = 40; WHO = {'base': '现状 candidate-b4-g1b', 'cand': '加回边后'}
TITLE = {'sill_inside': '门关闭 · 舱内门槛原机位 sill_inside', 'standing_sill': '门关闭 · 舱内站位低头原机位 standing-sill', 'sill_outside': '门关闭 · 舱外门槛原机位 sill_outside', 'sill_inside_mat': '门关闭 · 舱内门槛原机位', 'sill_open_mat': '坡道放下 · 自前厅看门槛'}
PAIRS = ('sill_inside', 'standing_sill', 'sill_outside')
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report'): REN += jl(j(RAW, f))['renders']
CAP = {}
for r in REN:
    f = r['file']; name, kind, tag = f[len('B4_'):-4].rsplit('_', 2); shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f)); im = Image.open(j(RAW, f)).convert('RGB')
    o = Image.new('RGB', (im.width, im.height + BAR), (24, 26, 30)); o.paste(im, (0, BAR)); ImageDraw.Draw(o).text((10, 7), '听澜 TL-26 · %s · %s · %s · CPU 预览（非客户端实拍）' % (TITLE[name], WHO[tag], '灰模' if kind == 'grey' else '材质预览'), fill=(230, 230, 230), font=FONT)
    o.save(j(BLD, 'views', f)); CAP[(name, tag)] = o; r['title'] = TITLE[name]; r['geometry'] = G1B if tag == 'base' else NAME
assert len(CAP) == len(REN) == 2 * len(PAIRS) + 2 and len([f for f in os.listdir(RAW) if f.endswith('.png')]) == len(REN)
for name in PAIRS:
    a, b = CAP[(name, 'base')], CAP[(name, 'cand')]; o = Image.new('RGB', (a.width + b.width + 8, a.height), (24, 26, 30)); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(j(BLD, 'views', 'B4_pair_%s.png' % name))
json.dump({'renders': REN, 'drawings': {'views/B4_section_sill_lip.png': 'section drawn from data/group.json and data/pieces.npz (model coordinates), not a render',
                                        'views/B4_coverage_sill_inside.png, views/B4_coverage_standing_sill.png': 'coverage maps from the original engineering cameras: one ray per pixel centre against every triangle of the ship, flat colours by part; geometry, not a render and not a capture'},
           'note': 'Blender Cycles CPU previews, 4 threads, 64 samples, AgX exposure 0; both versions share one script, camera, light set (the P0 preview lights: sun, grey world, plain room lights) and exposure; the whole ship is shown. Eye, target and field of view of the three pairs are '
                   'those of Evidence/TL26Batch04RampG1b (originals.json, standing/originals.json). "base" = ' + G1B + '/data/pieces.npz, "cand" = data/pieces.npz of this package. views/raw holds the unannotated 1280 x 720 frames. The preview lights are not the client lights: '
                   'how bright the line is in the client is for the engineering captures to show.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['w1_layout.py', 'w1_check.py', 'w1_view.py', 'w1_section.py', 'w1_pixels.py', 'w1_shots.py', 'w1_shots.json', 'w1_package.py', 'b4_common.py', 'b4_build_bl.py', 'runjob4.py', 'b2_kit.py', 'b2_shape.py', 'tl_geo.py', 'k6_fbxio.py']; os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(WORK, 'blend', BLEND + '.blend'), j(SRCD, BLEND + '.blend'))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-b4-g1c.md'), j(SRCD, 'README-b4-g1c.md')): shutil.copy2(j(S, 'README-b4-g1c.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD)); rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
PX = CK['info']['pixels']['cameras']; SW = CK['info']['sweep']; LN = CK['info']['lines']; RY = CK['info']['rays']; px = lambda k: {'seeOutBefore': PX[k]['seeOutBefore']['pixels'], 'seeOutAfter': PX[k]['seeOutAfter']['pixels'], 'fourSamplesPerPixelAfter': PX[k].get('fourSamplesPerPixel', {}).get('seeOutAfter'), 'eye': PX[k]['eye'], 'target': PX[k]['target'], 'hfov': PX[k]['hfov']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL26-BATCH-04 group 1, addition: a fixed cover lip on the inboard side of the sill of the port boarding door, so that the closed door cannot be looked through at the sill from inside', 'author': 'Claude',
     'request': {'userMessage': '2026-11-26', 'evidence': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch04RampG1b (验收简报.md, originals.json, standing/originals.json, review/sill-rays.json)', 'over': REL + G1B, 'contract': 'none'}, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BASES,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC}, 'replace': [], 'add': REP['add'], 'unchanged': REP['unchanged'], 'mount': MOUNT, 'rollback': ROLL,
     'lip': {k: GJ['lip'][k] for k in ('profileTN', 'profileAtX790UECm', 'outboardFaceAtT', 'heightOffTheFaceCm', 'topWidthCm', 'footOfTheBackSlopeAtT', 'letIntoTheHullCm', 'x', 'heightAboveTheSteepestLineCm', 'clearToBothFlightsClosedCm', 'swatch', 'triangles')}, 'frame': GJ['frame'], 'slot': GJ['slot'],
     'sight': {'file': 'data/check.json', 'reviewRays': {k: {'leaveTheShipBefore': RY[k]['leaveTheShipBefore'], 'stoppedAfter': RY[k]['stoppedAfter'], 'of': len(RY[k]['rays'])} for k in ('720', '1080')}, 'pixels': {k: px(k) for k in ('sill_inside 720p', 'sill_inside 1080p', 'standing-sill 1080p')},
               'randomLinesThroughTheGap': {'tried': LN['linesTried'], 'freeBefore': LN['runFreeBefore'], 'freeAfter': LN['runFreeAfter']}, 'what': 'geometry: rays against every triangle of the ship from the original eye, target and field of view. No client capture was made here'},
     'sweep': {'file': 'data/check.json', 'upper': {k: SW['upper'][k] for k in ('poses', 'stepDeg', 'crossings', 'nearestCm', 'nearestAtDeg', 'closedNearestByPiece', 'maxPointMoveInHalfAStepNearTheSillCm', 'nearestMinusThatCm')}, 'upperFloat32Crossings': SW['upper']['float32']['crossings'],
               'lowerFoldCrossings': SW['lowerFold']['crossings'], 'lowerTravelCrossings': SW['lowerTravel']['crossingsLowerVsLip']}, 'outside': CK['info']['outside'], 'observationHead': CK['info']['observationHead'],
     'mechanisms': REP['mechanisms'], 'collision': REP['collision'], 'checks': {'passed': CK['passed'], 'total': CK['total'], 'file': 'data/check.json', 'list': CK['checks']},
     'caveats': ['the sight checks are geometry (which pixels can see out), not brightness: no client capture was made; the engineering captures at the original cameras decide',
                 'the lip stops lines of sight; it is not an air seal - the 0.5 cm running gap behind it is as it was',
                 'the lip is gasket-coloured like the sill face it stands on, so inside it reads as a dark bar below the threshold strip of the door; it is 1.4 cm high and has no collision',
                 'root and ends are let 0.3 cm into the hull opening on purpose (32 edge-face crossings with reveal_boarding_door, a fixed part in its host)',
                 'not part of this task: the gap at the head of the door can be looked through from the head_inside camera too (see observationHead); the two side joints of the door are as they were',
                 'the grey and material views are Blender CPU previews with the P0 package preview lights'],
     'engineering': ['import fbx/%s.fbx as a new static mesh (slot MI_TL26_Surface) and mount it with the identity transform in the ship frame, static, with SM_TL26_Hull_Crew; no collision, no mechanism entry' % PART,
                     'keep the upper flight of candidate-b4-g1b, the lower flight of candidate-b4-g1 and the 107.5 cm travel as accepted',
                     'repeat the closed-door captures of sill_inside at 720p and 1080p and of standing-sill: the line across the frame should be gone; repeat the 15 + 15 rays of review/sill-rays.json: every ray should end on a solid first (here: on %s)' % PART,
                     'sweep the complete upper flight 0..134.0255 deg against %s: expected crossings 0 at every pose, nearest 0.64 cm with the door closed' % PART, 'sill_outside and closed-outside should show the joint unchanged', 'rollback: ' + ROLL]}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('B4_PACKAGE_OK', S256, len(rows) + 1)
