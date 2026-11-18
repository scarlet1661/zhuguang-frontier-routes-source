# MAIN635 (E631-05) packaging: re-check ArtRequests / contract, build candidate-crusher-silos-p1.building, SHA256SUMS, rename, handoff.
# Usage: python e1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, 'w'); FR = os.path.join(HERE, 'fr'); FA = os.path.join(HERE, 'fa'); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0])
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt); T_ = open(AR, encoding='utf-8').read(); assert '给 Claude（E631-05，先于 MAIN634）：另开 candidate-crusher-silos-p1' in T_
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-crusher-silo-main631.json'); assert sha(CONP).startswith('dd9b7064a541')
P0 = os.path.join(W11, 'candidate-crusher-silos-p0'); assert sha(os.path.join(P0, 'SHA256SUMS.txt')).startswith('4695a0ff'); P0F = os.path.join(P0, 'fbx', 'SM_W04_Mine_Crusher.fbx')
BR = jl(os.path.join(W, 'data', 'build-report.json')); CK = jl(os.path.join(W, 'data', 'check-report.json')); FBX = os.path.join(W, 'fbx', 'SM_W04_Mine_Crusher.fbx'); assert CK['allPassed'] and CK['fbx']['sha256'] == BR['candidate']['sha256'] == sha(FBX) and sha(FBX).startswith('7e88b353756c')
def load(p):
    d = K.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; return ar(g.one('Vertices')).reshape(-1, 3), P.reshape(-1, 3)
VA, TA = load(FBX); VB, TB = load(P0F)
dv = [v for v in range(len(VA)) if not np.array_equal(VA[v], VB[v])]; dfa = [int(f) for f in CK['checks']['onlyTheFrontBracesDifferFromP0'].get('triangles', [])] or sorted({f for f in range(len(TA)) if set(TA[f].tolist()) & set(dv)})
SCOPE = {'task': 'MAIN635 (E631-05)', 'p0': {'path': rel(P0F), 'sha256': sha(P0F)}, 'p1': {'sha256': sha(FBX), 'triangles': len(TA), 'vertices': len(VA)}, 'differingTriangles': dfa, 'differingVertices': dv,
         'check': CK['checks']['onlyTheFrontBracesDifferFromP0'], 'note': 'only the two camera-facing braces (old 315-degree position) moved; triangle and vertex counts and order as P0'}
SUP = {'task': 'MAIN635 (E631-05)', 'kind': 'read only check that rides with the main item', 'frontBraces': BR['frontBraces'], 'parameters': BR['parameters']['frontBrace'], 'outsideTheCone': CK['checks']['frontBracesOutsideTheCone'], 'touchAtBothEnds': CK['checks']['frontBracesTouchAtBothEnds']}
srch = jl(os.path.join(HERE, 'search.json')); srg = jl(os.path.join(HERE, 'search_game.json'))
SEARCH = {'task': 'MAIN635 (E631-05)', 'scene': 'Starship-Unreal-Lab/Automation/Evidence/Transfer622/clear/MineMouth.blend opened read only; mother rock = candidate-rim-p0, north wall = candidate-north-mouth-surface-p0, crusher = P1 without its front braces',
          'camera': 'berth-wide (eye site m (109.82, -109.82, 39.44))', 'cpuSlotSearch': {k: {'cameraAzimuthDeg': v['cameraAzimuthDeg'], 'candidates': v['candidates'], 'top': v['top']} for k, v in srch.items()},
          'shippedCaptureSearchPlus21': {'capture': 'Starship-Unreal-Lab/Automation/Evidence/Crusher631/native-slot/shipping/720/berth-wide.png', 'litThreshold': 15, 'candidates': srg['+21']['candidates'], 'top': srg['+21']['top'][:20],
                                         'rejectedChoice': 'head -60, foot -135, r 4.8: most samples over the lit cone, but it stands beside the unchanged 225-degree brace in the frame, so it does not read as a new brace'}}
FM = {'berth-wide': jl(os.path.join(FR, 'frame-metrics.json')), 'approach-near': jl(os.path.join(FA, 'frame-metrics.json')), 'light': 'CPU design light, two flat greys for the slots; not the game light', 'before': 'P0 (86f8ce2e)', 'after': 'P1'}
RR = {'berth-wide': jl(os.path.join(FR, 'render-record-berth-wide.json')), 'approach-near': jl(os.path.join(FA, 'render-record-approach-near.json'))}
DST = os.path.join(W11, 'candidate-crusher-silos-p1'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(a, os.path.join(BLD, *b.split('/'))); wj = lambda o, b: json.dump(o, open(os.path.join(BLD, *b.split('/')), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
cp(FBX, 'fbx/SM_W04_Mine_Crusher.fbx')
for f in ('build-report.json', 'check-report.json'): cp(os.path.join(W, 'data', f), 'data/' + f)
wj(SCOPE, 'data/change-scope.json'); wj(SUP, 'data/support-contact.json'); wj(SEARCH, 'data/placement-search.json'); wj(FM, 'data/frame-metrics.json'); wj(RR, 'data/render-record.json')
B0 = jl(os.path.join(P0, 'data', 'binding.json')); B0['task'] = 'MAIN635 (E631-05)'; B0['proposal']['replaceWith'] = 'fbx/SM_W04_Mine_Crusher.fbx (P1)'; B0['proposal']['slots'] = 'as P0 (installed test used MineShell / MineFrame)'; B0['rollback'] = 'import P0 (%s, 86f8ce2e) or the source again: %s (f7a2a120)' % (rel(P0F), BR['source']['path']); wj(B0, 'data/binding.json')
for D_, names in ((FR, ('crusher_berth-wide_before_720.png', 'crusher_berth-wide_after_720.png', 'crusher_berth-wide_pair_720.png', 'crusher_berth-wide_crop_1x.png', 'crusher_berth-wide_crop_3x.png')), (FA, ('crusher_approach-near_before_720.png', 'crusher_approach-near_after_720.png', 'crusher_approach-near_pair_720.png'))):
    for f in names: cp(os.path.join(D_, f), 'views/' + f)
for f in ('b1_build.py', 'c1_check.py', 'c2_p1.py', 'b3_search_bl.py', 'b4_search_game_bl.py', 'd1_frames_bl.py', 'd3_pairs.py', 'd4_approach.py', 'e1_package.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(os.path.join(HERE, 'README.md'), 'README.md')
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt'))
H = {'schema': 'main635-handoff/1', 'task': 'MAIN635 E631-05 ART-WORLD-11 crusher silos P1: only the two camera-facing braces moved so they cross the cone in front of it and run down to the base', 'author': 'Claude', 'date': '2026-11-18',
     'contract': {'path': rel(CONP), 'sha256Prefix': 'dd9b7064a541'}, 'alsoFollowed': 'ArtRequests MAIN635 E631-05 (read last at file time %s)' % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_W04_Mine_Crusher.fbx', 'sha256': sha(FBX), 'triangles': len(TA)}, 'previous': {'package': rel(P0), 'fbx': sha(P0F)}, 'attempts': 'second and last version allowed by the contract'},
     'frames': FM, 'judgement': '-21 silo: the new brace crosses the part of the cone that the shipped capture shows lit, expected to read at 1x; +21 silo: it crosses the cone flank that is in shade in the shipped capture, its lower end may still merge with the dark base. The base is nearly black under the installed lights, so the foot itself cannot gain contrast without changing slots or the envelope.',
     'backup': 'data/support-contact.json', 'forEngineering': {'E635-01': 'import 1164 triangles, slots as P0', 'E635-02': 'capture the berth at 720p / 1080p with the same save, camera and exposure as MAIN635', 'E635-03': 'if the braces still need magnification to be followed to the base, close MAIN631 as no gain (last attempt)'},
     'notDone': ['no engine import, no in-game frames', 'CPU frames use a design light and flat greys; the lit / shaded estimate uses the MAIN635 P0 capture']}
HP = os.path.join(W11, 'handoff-main635-crusher-silos-p1.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
