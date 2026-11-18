# MAIN631 packaging: re-check ArtRequests / contract, support-contact backup, build candidate-crusher-silos-p0.building, SHA256SUMS, rename, handoff.
import os, sys, json, shutil, hashlib, datetime, time, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, 'w'); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0])
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt); assert '## MAIN631 · 破碎机双缓冲仓卸料锥' in open(AR, encoding='utf-8').read()
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-crusher-silo-main631.json'); assert sha(CONP).startswith('dd9b7064a541')
BR = jl(os.path.join(W, 'data', 'build-report.json')); CK = jl(os.path.join(W, 'data', 'check-report.json')); FBX = os.path.join(W, 'fbx', 'SM_W04_Mine_Crusher.fbx'); assert CK['allPassed'] and CK['fbx']['sha256'] == BR['candidate']['sha256'] == sha(FBX)
# backup: support contact and old / new boundary (read only)
d = K.read(FBX); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3)
S = np.c_[VR[:, 1] / 100.0, VR[:, 0] / 100.0 + 117.0, VR[:, 2] / 100.0 - 2.05]; NF0 = BR['source']['triangles']; NV0 = BR['source']['vertices']; par = BR['parameters']
sil = []
for s in BR['silos']:
    cx, cy = s['centreSiteM']; new_v = [v for v in range(NV0, len(S)) if math.hypot(S[v][0] - cx, S[v][1] - cy) < 7]
    outlet = [v for v in new_v if abs(math.hypot(S[v][0] - cx, S[v][1] - cy) - par['outletRadius']) < 1e-6 and abs(S[v][2] - par['outletBottomZ']) < 1e-6]
    braces = [v for v in new_v if v not in outlet and math.hypot(S[v][0] - cx, S[v][1] - cy) > par['outletRadius'] + 0.1]
    feet = [S[v] for v in braces if S[v][2] < 4]; heads = [S[v] for v in braces if S[v][2] > 10]
    cone_r = lambda z: par['outletRadius'] + (par['barrelRadius'] - par['outletRadius']) * (z - par['outletTopZ']) / (par['cutZ'] - par['outletTopZ'])
    sil.append({'centreSiteM': [cx, cy], 'outletBottom': {'zM': par['outletBottomZ'], 'baseTopZM': 3.2, 'embeddedM': round(3.2 - par['outletBottomZ'], 2), 'insideBaseFootprint': True},
                'braceFeet': {'count': len(feet), 'zRangeM': [round(min(p[2] for p in feet), 3), round(max(p[2] for p in feet), 3)], 'embeddedInBaseM': [round(3.2 - max(p[2] for p in feet), 3), round(3.2 - min(p[2] for p in feet), 3)], 'insideBase8x8': all(abs(p[0] - cx) <= 4.0 and abs(p[1] - cy) <= 4.0 for p in feet)},
                'braceHeads': {'count': len(heads), 'radialM': [round(min(math.hypot(p[0] - cx, p[1] - cy) for p in heads), 2), round(max(math.hypot(p[0] - cx, p[1] - cy) for p in heads), 2)], 'zM': [round(min(p[2] for p in heads), 2), round(max(p[2] for p in heads), 2)],
                               'insideConeOrBarrel': all(math.hypot(p[0] - cx, p[1] - cy) < (cone_r(p[2]) if p[2] < par['cutZ'] else par['barrelRadius']) for p in heads), 'note': 'brace heads end inside the cone / barrel (embedded), so the strut visibly starts at the silo'},
                'oldNewBoundary': {'cutRingZM': par['cutZ'], 'cutRingVertices': s['movedVerticesBottomRingToCut'], 'keptAbove': 'barrel side planes, columns, UV0, radial normals, top cap, roof', 'newBelow': 'cone (slot 0), outlet + bottom cap (slot 1), 4 braces (slot 1)'}})
SUP = {'task': 'MAIN631', 'kind': 'read only check that rides with the main item', 'silos': sil, 'base': 'old base blocks unchanged (8 x 8 m, top at 3.2 m)'}
DST = os.path.join(W11, 'candidate-crusher-silos-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(a, os.path.join(BLD, *b.split('/')))
cp(FBX, 'fbx/SM_W04_Mine_Crusher.fbx')
for f in ('build-report.json', 'check-report.json'): cp(os.path.join(W, 'data', f), 'data/' + f)
cp(os.path.join(W, 'frames', 'frame-metrics.json'), 'data/frame-metrics.json'); cp(os.path.join(W, 'frames', 'render-record-berth-wide-approach-near.json'), 'data/render-record.json')
for f in sorted(os.listdir(os.path.join(W, 'frames'))):
    if f.endswith('.png'): cp(os.path.join(W, 'frames', f), 'views/' + f)
for f in ('b1_build.py', 'c1_check.py', 'd1_frames_bl.py', 'd2_pairs.py', 'e1_package.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(os.path.join(HERE, 'README.md'), 'README.md')
json.dump(SUP, open(os.path.join(BLD, 'data', 'support-contact.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
SCOPE = {'task': 'MAIN631', 'source': BR['source'], 'candidate': BR['candidate'], 'keptPlanesMovedCorners': [f for s in BR['silos'] for f in s['sideTriangles']], 'ordinalsReusedForNewFaces': [f for f in BR['changedTriangles']['reusedOrdinals'] if f not in [x for s in BR['silos'] for x in s['sideTriangles']]],
         'appended': BR['changedTriangles']['appended'], 'movedVertices': BR['movedVertices'], 'newVertices': BR['newVertices'], 'untouchedTriangles': CK['checks']['untouchedTriangles']['count'], 'bySlotOfChanged': BR['bySlot']}
json.dump(SCOPE, open(os.path.join(BLD, 'data', 'change-scope.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
ASM = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json'); row = [p for p in jl(ASM)['pieces'] if p['id'] == 'belt_mine/002'][0]
BIND = {'task': 'MAIN631', 'row': {k: row.get(k) for k in ('id', 'asset', 'visualAsset', 'forcedLod')}, 'assemblyReadOnly': {'path': rel(ASM), 'sha256': sha(ASM)}, 'proposal': {'visualAsset': row.get('visualAsset'), 'replaceWith': 'fbx/SM_W04_Mine_Crusher.fbx', 'asset': 'unchanged (queries and collision)', 'slots': 'MI_W04_GreyStructure / MI_W04_GreyDark as the source', 'pivot': 'unchanged'},
        'rollback': 'import the source again: %s (f7a2a120)' % BR['source']['path']}
json.dump(BIND, open(os.path.join(BLD, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); FM = jl(os.path.join(DST, 'data', 'frame-metrics.json'))
H = {'schema': 'main631-handoff/1', 'task': 'MAIN631 ART-WORLD-11 crusher buffer silos: discharge cones, short outlets and braces landing on the old bases, inside the old envelope, one independent display mesh', 'author': 'Claude', 'date': '2026-11-18',
     'contract': {'path': rel(CONP), 'sha256Prefix': 'dd9b7064a541'}, 'alsoFollowed': 'ArtRequests MAIN631 (read last at file time %s)' % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_W04_Mine_Crusher.fbx', 'sha256': BR['candidate']['sha256'], 'triangles': BR['candidate']['triangles']}, 'source': {'path': BR['source']['path'], 'sha256': BR['source']['sha256']}, 'attempts': 'one version (two allowed)'},
     'frames': {'berth-wide': FM['berth-wide'], 'approach-near': FM['approach-near'], 'light': 'CPU design light, two flat greys for the slots; not the game light'},
     'judgement': 'at the berth the cone, outlet and braces read in the 720p full frame without magnification; at 734 m the loading line (conveyor truss) is unchanged',
     'backup': 'data/support-contact.json', 'forEngineering': {'E631-01': 'import 1164 triangles, slots as the source', 'E631-02': 'capture berth and 734 m at 720p / 1080p under the installed lights', 'E631-03': 'the upper part of the old base block is now exposed', 'E631-04': 'cone continues the barrel strip (about 11 % stretch on the slant); outlet and braces use the base dark strip'},
     'notDone': ['no engine import, no in-game frames', 'CPU frames use a design light and flat greys']}
HP = os.path.join(W11, 'handoff-main631-crusher-silos.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP)); print('SUPPORT', json.dumps(sil, ensure_ascii=False)[:700])
