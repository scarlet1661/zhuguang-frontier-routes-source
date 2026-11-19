# MAIN640 packaging: re-check ArtRequests, build candidate-yard-markings-p0.building, SHA256SUMS, rename, handoff.
# Usage: python f1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, 'w'); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
T_ = open(AR, encoding='utf-8').read(); assert '## MAIN640 · 石脊露天泊位讨论稿工程回执' in T_ and 'Claude 续作沿用 MAIN640 石脊泊位标线范围' in T_ and 'Claude 的主备沿用 MAIN640' in T_
ROOT = os.path.join(GA, 'ART-LAYOUT-634-port-berths'); assert os.path.isdir(os.path.join(ROOT, 'discussion-p0'))
DST = os.path.join(ROOT, 'candidate-yard-markings-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
BR = jl(os.path.join(W, 'data', 'build-report.json')); CK = jl(os.path.join(W, 'data', 'check-report.json')); FB = os.path.join(W, 'fbx', BR['fbx']['name'] + '.fbx')
assert CK['allPassed'] and CK['fbx']['sha256'] == BR['fbx']['sha256'] == sha(FB)
for d_ in ('fbx', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(a, os.path.join(BLD, *b.split('/')))
cp(FB, 'fbx/' + os.path.basename(FB))
for f in ('build-report.json', 'check-report.json', 'preview-facts.json', 'c03-footprint.json'): cp(os.path.join(W, 'data', f), 'data/' + f)
for a, b in (('pair_720.png', 'pair_720.png'), ('photo_before_720.png', 'photo_before_720.png'), ('preview_after_720.png', 'preview_after_720_COMPOSITE.png'), ('plan_top_720.png', 'plan_top_720.png')): cp(os.path.join(W, a), 'views/' + b)
for f in ('b1_build.py', 'c1_check.py', 'd1_preview.py', 'e1_plan.py', 'f1_package.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(os.path.join(HERE, 'README.md'), 'README.md')
MAT = '/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Materials/'
BIND = {'task': 'MAIN640', 'asset': {'fbx': 'fbx/' + os.path.basename(FB), 'sha256': sha(FB), 'suggestedContentPath': '/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Meshes/' + BR['fbx']['name'] + ' (engineering decides; isolated import)', 'triangles': BR['fbx']['triangles']},
        'units': 'FBX raw metres, UnitScaleFactor 100 from the template -> Unreal centimetres', 'frame': BR['frame'], 'heightCm': -164.9,
        'siteTransform': {'parent': 'SurfaceRoots["mine_surface"] (component mine_surface_greybox, relative location FWayfarerFlight::Port("mine_surface"))', 'relativeLocationCm': [0, 0, 0], 'relativeRotationDeg': [0, 0, 0], 'relativeScale': [1, 1, 1], 'sameAs': 'WayfarerSurfaceArt.cpp places SM_AGP005B_PadMarkings at relative (0, 0, 0) under the same root'},
        'materials': [{'slot': 0, 'name': 'MI_AGP005B_PaintYellow', 'path': MAT + 'MI_AGP005B_PaintYellow', 'use': 'lane / spur dashed centre lines'}, {'slot': 1, 'name': 'MI_AGP005B_PaintWhite', 'path': MAT + 'MI_AGP005B_PaintWhite', 'use': 'bay outlines, numbers, strips, lane / spur edges, arrows'}, {'slot': 2, 'name': 'MI_AGP005B_LampAmber', 'path': MAT + 'MI_AGP005B_LampAmber', 'use': 'lane edge lamp studs'}],
        'collision': 'none: no UCX in the FBX; set the component NoCollision, no overlap events, no navigation influence (as the installed markings)', 'notTouched': ['02 box and all installed AGP005B pieces', 'fence', 'approach route', 'loading', 'saves'],
        'rollback': 'remove (or do not register) this one component; nothing else changes, no file needs restoring'}
json.dump(BIND, open(os.path.join(BLD, 'data', 'import-binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); PF = jl(os.path.join(W, 'data', 'preview-facts.json')); C3 = jl(os.path.join(W, 'data', 'c03-footprint.json'))
H = {'schema': 'main640-handoff/1', 'task': 'MAIN640 石脊矿港 ground markings sample: 01 / 03 neighbour bays, 8 m shared lane and spur, one isolated display mesh; backup C-03 parked / loading footprints', 'author': 'Claude', 'date': '2026-11-18',
     'basis': 'ArtRequests MAIN640 (+ MAIN641 "Claude 续作沿用 MAIN640 石脊泊位标线范围" and MAIN642 "Claude 的主备沿用 MAIN640", read last at file time %s) and the user\'s direct instruction of 2026-11-18; no contract file' % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': BIND['asset'], 'binding': 'data/import-binding.json'},
     'preview': {'before': 'Starship-Unreal-Lab/Automation/Evidence/Session373/shipping/720/mine-landed.png (5cb8ebae...)', 'after': 'views/preview_after_720_COMPOSITE.png = CPU composite, not an engine capture', 'lineWidthPx': PF['lineWidthPx']},
     'judgement': '01 white outline and the lane (white edges + arrows) read at 720p 1x and differ from the 02 yellow box; the 01 number does not read at this camera angle (strokes 2-3 px); the spur / exit is outside this camera, its direction only shows by the lane arrows; 03 is behind the camera (plan view). Stopped at this version as MAIN640 asks.',
     'backup': {'file': 'data/c03-footprint.json', 'parkedExtentSiteM': C3['parkedExtentSiteM'], 'loadingExtentSiteM': C3['loadingExtentSiteM'], 'hullLengthM': C3['sanity']['hullLengthM'], 'finding': 'C-03 cargo doors and lift deploy to port (-y); the 02 cargo strip and the new lane are on +y; the hull tail (x -16.85) passes the 02 box aft line by 3.12 m and reaches the approach chevrons'},
     'forEngineering': {'E640-01': 'isolated import of fbx/SM_AGP005B_YardMarkings640.fbx under the mine_surface root at (0,0,0), three installed MIs, NoCollision', 'E640-02': 'same-camera 720p / 1080p capture of the landing view; judge 01 and the lane against the 02 yellow box at 1x', 'E640-03': 'the fence has no opening at the spur (x +-4); a gate is engineering\'s call', 'E640-04': 'C-03 parks with its cargo side to -y while the 02 strip and lane are on +y: parking heading / side is engineering\'s call'},
     'notDone': ['no engine import, no in-game capture', 'preview has no PaintMask wear', 'no ship / equipment / fence / collision / route change']}
HP = os.path.join(ROOT, 'handoff-main640-yard-markings.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
