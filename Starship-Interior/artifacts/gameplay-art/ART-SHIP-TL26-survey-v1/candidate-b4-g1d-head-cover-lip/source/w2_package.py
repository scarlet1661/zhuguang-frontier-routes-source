# ART-SHIP-TL26 TL26-BATCH-04 group 1d (Claude): package in <pkg>.building, SHA256SUMS, rename (freeze once); writes the sibling source directory and
# the handoff file. One new FBX: SM_TL26_BoardingHeadLip. Both flights, the sill lip, the mechanism data and the collision set stay where they are.
# Usage: python w2_package.py <scratch dir> <work dir> <evidence dir>
import sys, os, json, hashlib, shutil, subprocess
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
S, WORK, EV = sys.argv[1:4]; j = os.path.join; jl = lambda p: json.load(open(p, encoding='utf-8')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'; NAME = 'candidate-b4-g1d-head-cover-lip'; SRC = 'source-b4-g1d-head-cover-lip'; HO = 'handoff-b4-g1d-head-cover-lip.json'
PART, SILL, UPPER, LOWER, BLEND = 'SM_TL26_BoardingHeadLip', 'SM_TL26_BoardingSillLip', 'SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower', 'TL26_batch04_group1d'
G1, G1A, G1B, G1C = 'candidate-b4-g1-boarding-ramp', 'candidate-b4-g1a-ramp-touchdown', 'candidate-b4-g1b-ramp-reveal-clearance', 'candidate-b4-g1c-sill-cover-lip'
PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO); assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen package, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('data', 'fbx', 'blend', 'views', 'views/raw', 'source'): os.makedirs(j(BLD, *d.split('/')))
CK = jl(j(WORK, 'data', 'check.json')); GJ = jl(j(WORK, 'data', 'group.json')); assert CK['passed'] == CK['total'] and CK['info']['fbx'], 'checks'
FB = CK['info']['fbx']; fbx = j(WORK, 'fbx', PART + '.fbx'); KF = CK['info']['kept']['files']
assert sha(fbx) == FB['sha256'] and sha(j(ART, G1B, 'fbx', UPPER + '.fbx')) == KF['upperFlight']['sha256'] and sha(j(ART, G1, 'fbx', LOWER + '.fbx')) == KF['lowerFlight']['sha256'] and sha(j(ART, G1C, 'fbx', SILL + '.fbx')) == KF['sillLip']['sha256']
BASES = {k: {'package': REL + k, 'sha256sums': sha(j(ART, k, 'SHA256SUMS.txt')), 'commit': v} for k, v in (('staging-p0', '17b844aa'), (G1, '2efd057f'), (G1A, '9d1cfcc1'), (G1B, '2068373d'), (G1C, '891606b8'))}
shutil.copy2(fbx, j(BLD, 'fbx', PART + '.fbx')); shutil.copy2(j(WORK, 'blend', BLEND + '.blend'), j(BLD, 'blend', BLEND + '.blend'))
for f in ('check.json', 'group.json', 'pieces.npz', 'build-report.json', 'see-out-pixels.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
ROLL = 'remove the part %s (delete or hide the one static mesh); nothing else was changed, the ship is then candidate-b4-g1c again' % PART
MOUNT = {'schema': 'tl26-mount/1', 'part': PART, 'file': 'fbx/%s.fbx' % PART, 'sha256': FB['sha256'], 'triangles': FB['triangles'], 'polygons': FB['polygons'], 'boundsUECm': FB['boundsUECm'], **{k: GJ['mount'][k] for k in ('parent', 'transformRows', 'convention', 'slot', 'collision')},
         'mechanism': 'none: the part does not move and is not a member of boarding_ramp', 'private': 'a part of this ship only (汐原「听澜」TL-26); it is not a shared or reusable asset', 'rollback': ROLL}
json.dump(MOUNT, open(j(BLD, 'data', 'mount.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
REP = {'schema': 'tl26-replacement/1', 'replace': [], 'add': [{'part': PART, 'file': 'fbx/%s.fbx' % PART, 'sha256': FB['sha256'], 'triangles': FB['triangles'], 'polygons': FB['polygons'], 'mount': 'data/mount.json (identity, static, rides with SM_TL26_Hull_Crew)', 'rollback': ROLL}],
       'unchanged': [{'part': UPPER, 'file': REL + G1B + '/fbx/%s.fbx' % UPPER, 'sha256': KF['upperFlight']['sha256']}, {'part': LOWER, 'file': REL + G1 + '/fbx/%s.fbx' % LOWER, 'sha256': KF['lowerFlight']['sha256']}, {'part': SILL, 'file': REL + G1C + '/fbx/%s.fbx' % SILL, 'sha256': KF['sillLip']['sha256']}],
       'slot': 'MI_TL26_Surface, UV0 UVMap + UV1, node and export settings as the upper flight file', 'mechanisms': 'not changed: staging-p0/data/mechanisms.json with the travel of ' + G1A + '/data/mechanism-proposal.json (extendCm 107.5)', 'collision': 'unchanged (86 boxes), none added for the lip',
       'shipTriangles': GJ['shipTriangles'], 'shipParts': GJ['shipParts']}
json.dump(REP, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for scr, args in (('w2_section.py', [WORK, j(BLD, 'views', 'B4_section_head_lip.png')]), ('w2_pixels.py', [EV, WORK, j(BLD, 'views')])):
    r = subprocess.run([sys.executable, '-B', j(S, scr)] + args, capture_output=True, text=True, encoding='utf-8', errors='replace'); assert r.returncode == 0, r.stderr; print(r.stdout.strip())
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 21); RAW = j(WORK, 'views', 'raw'); REN = []; BAR = 40; WHO = {'base': '现状 candidate-b4-g1c', 'cand': '加回边后'}
TITLE = {'head_inside': '门关闭 · 舱内门楣原机位 head_inside', 'standing_head': '门关闭 · 舱内站位抬头原机位 standing-head', 'head_outside': '门关闭 · 舱外门楣原机位 head_outside', 'head_inside_mat': '门关闭 · 舱内门楣原机位', 'head_open_mat': '坡道放下 · 自前厅抬头看门楣'}
PAIRS = ('head_inside', 'standing_head', 'head_outside')
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report'): REN += jl(j(RAW, f))['renders']
CAP = {}
for r in REN:
    f = r['file']; name, kind, tag = f[len('B4_'):-4].rsplit('_', 2); shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f)); im = Image.open(j(RAW, f)).convert('RGB')
    o = Image.new('RGB', (im.width, im.height + BAR), (24, 26, 30)); o.paste(im, (0, BAR)); ImageDraw.Draw(o).text((10, 7), '听澜 TL-26 · %s · %s · %s · CPU 预览（非客户端实拍）' % (TITLE[name], WHO[tag], '灰模' if kind == 'grey' else '材质预览'), fill=(230, 230, 230), font=FONT)
    o.save(j(BLD, 'views', f)); CAP[(name, tag)] = o; r['title'] = TITLE[name]; r['geometry'] = G1C if tag == 'base' else NAME
assert len(CAP) == len(REN) == 2 * len(PAIRS) + 2 and len([f for f in os.listdir(RAW) if f.endswith('.png')]) == len(REN)
for name in PAIRS:
    a, b = CAP[(name, 'base')], CAP[(name, 'cand')]; o = Image.new('RGB', (a.width + b.width + 8, a.height), (24, 26, 30)); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(j(BLD, 'views', 'B4_pair_%s.png' % name))
json.dump({'renders': REN, 'drawings': {'views/B4_section_head_lip.png': 'section drawn from data/group.json and data/pieces.npz (model coordinates), not a render',
                                        'views/B4_coverage_head_inside.png': 'coverage map from the original engineering camera: one ray per pixel centre against every triangle of the ship, flat colours by part; geometry, not a render and not a capture'},
           'note': 'Blender Cycles CPU previews, 4 threads, 64 samples, AgX exposure 0; both versions share one script, camera, light set (the P0 preview lights: sun, grey world, plain room lights) and exposure; the whole ship is shown. Eye, target and field of view of the three pairs are '
                   'those of Evidence/TL26Batch04RampG1b (originals.json, standing/originals.json). "base" = ' + G1C + '/data/pieces.npz, "cand" = data/pieces.npz of this package. views/raw holds the unannotated 1280 x 720 frames. The preview lights are not the client lights.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['w2_layout.py', 'w2_check.py', 'w1_view.py', 'w2_section.py', 'w2_pixels.py', 'w2_shots.py', 'w2_shots.json', 'w2_package.py', 'b4_common.py', 'b4_build_bl.py', 'runjob4.py', 'b2_kit.py', 'b2_shape.py', 'tl_geo.py', 'k6_fbxio.py']; os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(WORK, 'blend', BLEND + '.blend'), j(SRCD, BLEND + '.blend'))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-b4-g1d.md'), j(SRCD, 'README-b4-g1d.md')): shutil.copy2(j(S, 'README-b4-g1d.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD)); rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
PX = CK['info']['pixels']['cameras']; SW = CK['info']['sweep']; LN = CK['info']['lines']; RY = CK['info']['rays']; px = lambda k: {'seeOutBefore': PX[k]['seeOutBefore']['pixels'], 'seeOutAfter': PX[k]['seeOutAfter']['pixels'], 'fourSamplesPerPixelAfter': PX[k].get('fourSamplesPerPixel', {}).get('seeOutAfter'), 'eye': PX[k]['eye'], 'target': PX[k]['target'], 'hfov': PX[k]['hfov']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL26-BATCH-04 group 1, addition: a fixed cover lip on the inboard side of the head of the port boarding door, so that the closed door cannot be looked through at the head from inside', 'author': 'Claude',
     'request': {'userMessage': '2026-11-26 ("the head too")', 'evidence': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch04RampG1b (originals.json, standing/originals.json) and observationHead of handoff-b4-g1c-sill-cover-lip.json', 'over': REL + G1C, 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BASES, 'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC}, 'replace': [], 'add': REP['add'], 'unchanged': REP['unchanged'], 'mount': MOUNT, 'rollback': ROLL,
     'lip': {k: GJ['lip'][k] for k in ('profileSV', 'profileTN', 'profileAtX790UECm', 'faceTowardsTheDoorAtV', 'freeEdgeAtS', 'freeEdgeThicknessCm', 'hangsBelowTheFaceCm', 'letIntoTheHullCm', 'x', 'steepestLineMeetsItsPlaneAtS', 'reachesBeyondTheSteepestLineCm', 'aboveTheHighestPointOfTheFlightsCm',
                                       'clearToBothFlightsClosedCm', 'wallLiner', 'swatch', 'triangles')}, 'frame': GJ['frame'], 'slot': GJ['slot'], 'whyThisShape': GJ['envelope'],
     'sight': {'file': 'data/check.json', 'reviewRays': {k: {'leaveTheShipBefore': RY[k]['leaveTheShipBefore'], 'stoppedAfter': RY[k]['stoppedAfter'], 'of': len(RY[k]['rays']), 'pixels': [r['pixel'] for r in RY[k]['rays']]} for k in ('720', '1080')},
               'pixels': {k: px(k) for k in ('head_inside 720p', 'head_inside 1080p', 'standing-head 1080p')}, 'randomLinesThroughTheGap': {'tried': LN['linesTried'], 'freeBefore': LN['runFreeBefore'], 'freeAfter': LN['runFreeAfter']},
               'what': 'geometry: rays against every triangle of the ship from the original eye, target and field of view. No client capture was made here. The 15 + 15 rays were chosen here (engineering listed none for the head)'},
     'sweep': {'file': 'data/check.json', 'upper': {k: SW['upper'][k] for k in ('poses', 'stepDeg', 'crossings', 'nearestCm', 'nearestAtDeg', 'closedNearestByPiece', 'at0.125DegCm', 'at1DegCm', 'maxPointMoveInHalfAStepAtTheHeadCm')}, 'upperFloat32Crossings': SW['upper']['float32']['crossings'],
               'lowerFoldCrossings': SW['lowerFold']['crossings'], 'lowerFoldNearestCm': SW['lowerFold']['nearestCm'], 'lowerTravelCrossings': SW['lowerTravel']['crossingsLowerVsLip']}, 'outside': CK['info']['outside'],
     'mechanisms': REP['mechanisms'], 'collision': REP['collision'], 'checks': {'passed': CK['passed'], 'total': CK['total'], 'file': 'data/check.json', 'list': CK['checks']},
     'caveats': ['the sight checks are geometry (which pixels can see out), not brightness: no client capture was made; engineering measured no brightening at the head in the current lighting, so there is no captured "before" line to compare with',
                 'the lip stops lines of sight; it is not an air seal - the 0.5 cm running gap behind it is as it was',
                 'the lip is gasket-coloured like the head face it hangs from; it hangs 3.5 cm below the head face, its lower edge at Z 202.7, and has no collision',
                 'it is 0.6 cm inboard of the highest point of the closed flights (the tops of the side channels, v 9.6); a bar on the head face as at the sill is not possible there, see whyThisShape',
                 'root and ends are let 0.3 cm into the hull opening on purpose (36 edge-face crossings with reveal_boarding_door, a fixed part in its host); its room side runs 0.13 cm inside the wall liner beside the door',
                 'the two side joints of the door are as they were', 'the grey and material views are Blender CPU previews with the P0 package preview lights'],
     'engineering': ['import fbx/%s.fbx as a new static mesh (slot MI_TL26_Surface) and mount it with the identity transform in the ship frame, static, with SM_TL26_Hull_Crew; no collision, no mechanism entry' % PART,
                     'keep the upper flight of candidate-b4-g1b, the lower flight of candidate-b4-g1, the 107.5 cm travel and the sill lip of candidate-b4-g1c',
                     'repeat the closed-door captures of head_inside at 720p and 1080p and of standing-head; repeat the 15 + 15 rays listed under sight.reviewRays: every ray should end on a solid first (here: on %s)' % PART,
                     'sweep the complete upper flight 0..134.0255 deg against %s: expected crossings 0 at every pose, nearest 0.60 cm with the door closed' % PART, 'head_outside should show the joint unchanged', 'rollback: ' + ROLL]}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('B4_PACKAGE_OK', S256, len(rows) + 1)
