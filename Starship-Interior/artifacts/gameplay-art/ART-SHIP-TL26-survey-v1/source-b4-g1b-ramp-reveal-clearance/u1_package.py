# ART-SHIP-TL26 TL26-BATCH-04 group 1, rework of the upper flight (Claude): package in <pkg>.building, SHA256SUMS, rename (freeze once); writes the
# sibling source directory and the handoff file. One FBX: SM_TL26_BoardingRamp. The lower flight and the mechanism proposal stay where they are.
# Usage: python u1_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, subprocess
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
S, WORK = sys.argv[1:3]; j = os.path.join; jl = lambda p: json.load(open(p, encoding='utf-8')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'; NAME = 'candidate-b4-g1b-ramp-reveal-clearance'; SRC = 'source-b4-g1b-ramp-reveal-clearance'; HO = 'handoff-b4-g1b-ramp-reveal-clearance.json'
PART, LOWER, G1, G1A, BLEND = 'SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower', 'candidate-b4-g1-boarding-ramp', 'candidate-b4-g1a-ramp-touchdown', 'TL26_batch04_group1b'
PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO); assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen package, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('data', 'fbx', 'blend', 'views', 'views/raw', 'source'): os.makedirs(j(BLD, *d.split('/')))
CK = jl(j(WORK, 'data', 'check.json')); GJ = jl(j(WORK, 'data', 'group.json')); assert CK['passed'] == CK['total'] and 'fbx' in CK['info'] and CK['info']['fbx'], 'checks'
FB = CK['info']['fbx'][PART]; fbx = j(WORK, 'fbx', PART + '.fbx'); assert sha(fbx) == FB['candidate']['sha256'] and sha(j(ART, G1, 'fbx', PART + '.fbx')) == FB['base']['sha256'] and sha(j(ART, G1, 'fbx', LOWER + '.fbx')) == CK['info']['lowerFlightFbx']['sha256']
BASES = {k: {'package': REL + k, 'sha256sums': sha(j(ART, k, 'SHA256SUMS.txt')), 'commit': v} for k, v in (('staging-p0', '17b844aa'), (G1, '2efd057f'), (G1A, '9d1cfcc1'))}
shutil.copy2(fbx, j(BLD, 'fbx', PART + '.fbx')); shutil.copy2(j(WORK, 'blend', BLEND + '.blend'), j(BLD, 'blend', BLEND + '.blend'))
for f in ('check.json', 'group.json', 'pieces.npz', 'build-report.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
REP = {'schema': 'tl26-replacement/1', 'replace': [{'part': PART, 'file': 'fbx/%s.fbx' % PART, 'sha256': FB['candidate']['sha256'], 'triangles': FB['candidate']['triangles'], 'polygons': FB['candidate']['polygons'],
                                                    'over': {'file': REL + G1 + '/fbx/%s.fbx' % PART, 'sha256': FB['base']['sha256'], 'triangles': FB['base']['triangles']}, 'rollback': 'take the file under "over" again',
                                                    'polygonsEqualToOver': FB['polygonsEqualToBase'], 'polygonsReplaced': FB['polygonsAdded'], 'trianglesChanged': GJ['changed']['triangles']}],
       'unchanged': [{'part': LOWER, 'file': REL + G1 + '/fbx/%s.fbx' % LOWER, 'sha256': CK['info']['lowerFlightFbx']['sha256']}], 'slot': 'MI_TL26_Surface, UV0 UVMap + UV1, node and export settings as the group 1 file',
       'mechanisms': 'not changed here: staging-p0/data/mechanisms.json with the travel of ' + G1A + '/data/mechanism-proposal.json (extendCm 107.5)', 'collision': 'unchanged (86 boxes)', 'shipTriangles': {'before': GJ['shipTriangles'], 'after': GJ['shipTriangles']}}
json.dump(REP, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
r = subprocess.run([sys.executable, '-B', j(S, 'u1_section.py'), WORK, j(BLD, 'views', 'B4_section_ramp_ends.png')], capture_output=True, text=True); assert r.returncode == 0, r.stderr
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 21); RAW = j(WORK, 'views', 'raw'); REN = []; BAR = 40; WHO = {'base': '第一组原件', 'cand': '本次返修'}
TITLE = {'sill_inside': '门关闭 · 自舱内俯看门槛端', 'head_inside': '门关闭 · 自舱内仰看门楣端', 'sill_outside': '门关闭 · 自船外看门槛枢轴线', 'head_outside': '门关闭 · 自船外看门楣'}
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report'): REN += jl(j(RAW, f))['renders']
CAP = {}
for r in REN:
    f = r['file']; name, kind, tag = f[len('B4_'):-4].rsplit('_', 2); shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f)); im = Image.open(j(RAW, f)).convert('RGB')
    o = Image.new('RGB', (im.width, im.height + BAR), (24, 26, 30)); o.paste(im, (0, BAR)); ImageDraw.Draw(o).text((10, 7), '听澜 TL-26 · %s · %s · 灰模 · CPU 预览（非客户端实拍）' % (TITLE[name], WHO[tag]), fill=(230, 230, 230), font=FONT)
    o.save(j(BLD, 'views', f)); CAP[(name, tag)] = o; r['title'] = TITLE[name]; r['geometry'] = G1 if tag == 'base' else NAME
assert len(CAP) == len(REN) == 2 * len(TITLE) and len([f for f in os.listdir(RAW) if f.endswith('.png')]) == len(REN)
for name in TITLE:
    a, b = CAP[(name, 'base')], CAP[(name, 'cand')]; o = Image.new('RGB', (a.width + b.width + 8, a.height), (24, 26, 30)); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(j(BLD, 'views', 'B4_pair_%s.png' % name))
json.dump({'renders': REN, 'section': 'views/B4_section_ramp_ends.png is a drawing made from data/group.json (model coordinates), not a render',
           'note': 'Blender Cycles CPU previews, grey model, 4 threads, 64 samples, AgX exposure 0; both versions share one script, camera, light set (the P0 preview lights) and exposure. Door closed; hull shown, lining left out. "base" = ' + G1 + '/data/pieces.npz, '
                   '"cand" = data/pieces.npz of this package. views/raw holds the unannotated 1280 x 720 frames.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['u1_layout.py', 'u1_check.py', 'u1_section.py', 'u1_shots.json', 'u1_package.py', 'b4_common.py', 'b4_build_bl.py', 'runjob4.py', 'b2_kit.py', 'b2_shape.py', 'tl_geo.py', 'k6_fbxio.py']; os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(WORK, 'blend', BLEND + '.blend'), j(SRCD, BLEND + '.blend'))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-b4-g1b.md'), j(SRCD, 'README-b4-g1b.md')): shutil.copy2(j(S, 'README-b4-g1b.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD)); rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
F = CK['info']['fold']; CL = CK['info']['closed']; LW = CK['info']['lower']
H = {'schema': 'tl26-handoff/1', 'task': 'TL26-BATCH-04 group 1, rework: relief of the two ends of the upper flight of the port boarding ramp against the hull opening (door closed and the first 31 degrees)', 'author': 'Claude',
     'request': {'userMessage': '2026-11-26', 'evidence': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch04Ramp/reveal-clearance.json', 'over': REL + G1, 'contract': 'none'}, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BASES,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC}, 'replace': REP['replace'], 'unchanged': REP['unchanged'], 'add': [],
     'changed': {'gapCm': GJ['gapCm'], 'polygons': GJ['changed']['polygons'], 'triangles': GJ['changed']['triangles'], 'byPiece': GJ['changed']['byPiece'], 'ends': GJ['ends'], 'list': 'data/group.json -> changed.list (polygon and triangle numbers in the order of the part, local and ship coordinates)'},
     'sweep': {'file': 'data/check.json', 'doorClosed': {'crossings': CL['crossingsVsShip'], 'group1Crossings': CL['group1']['crossingsVsShip'], 'behindLeaningFaceCm': CL['deepestBehindLeaningFaceCm'], 'distanceToEachFaceOfTheOpeningCm': CL['distanceToEachFaceOfTheOpeningCm']},
               'fold': {'poses': F['poses'], 'crossings': F['crossingsVsShip'], 'at0.25Deg': F['fine']['crossingsVsShip'], 'float32': F['float32']['crossingsVsShip'], 'nearestToRevealCm': F['nearestToRevealCm'], 'nearestToShipCm': F['nearestToShipCm'], 'nearestAtDeg': F['nearestAtDeg'], 'nearestAgainst': F['nearestAgainst'],
                        'group1Crossings': F['group1']['crossingsVsShip']}, 'lower': {'nearestToUpperCm': LW['travel']['nearestToUpperCm'], 'railUnderLipAtFullTravelCm': LW['travel']['railUnderLipAtFullTravelCm'], 'travelCrossings': LW['travel']['crossingsVsUpper'] + LW['travel']['crossingsVsShip'], 'foldBothFlightsCrossings': LW['nest']['foldBothFlightsCrossingsVsShip']}},
     'mechanisms': REP['mechanisms'], 'collision': REP['collision'], 'checks': {'passed': CK['passed'], 'total': CK['total'], 'file': 'data/check.json', 'list': CK['checks']},
     'caveats': ['a 0.5 cm joint now runs along the sill and the head of the door, as it already did along both sides; no seal is modelled in it', 'the tread is 1.82 cm shorter at each end; its plane and width are unchanged', 'clearances are exact per pose; the pose is sampled (1 deg, 0.25 deg)',
                 'the grey views are Blender CPU previews with the P0 package preview lights; the section is a drawing from model coordinates'],
     'engineering': ['re-import fbx/SM_TL26_BoardingRamp.fbx over the mesh of the same name (identity transform, slot MI_TL26_Surface); the lower flight stays the group 1 file, the travel stays 107.5 cm',
                     'repeat the fold sweep 0..134.0255 deg of the complete upper flight against SM_TL26_Hull_Crew: expected crossings 0 at every pose, 0 cm behind the leaning faces at sill and head, 0.5 cm from the four faces of the opening when closed',
                     'the lower flight: 0.19 cm over the upper tread, 41 cm of rail under the lips at full travel, as before']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('B4_PACKAGE_OK', S256, len(rows) + 1)
