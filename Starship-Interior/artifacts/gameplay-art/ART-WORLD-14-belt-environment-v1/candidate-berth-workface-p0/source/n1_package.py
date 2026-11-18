# MAIN624 packaging: re-check ArtRequests / contract, build candidate-berth-workface-p0.building, derived data, SHA256SUMS, rename with retries, handoff.
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, 'w'); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
W14 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
txt = open(AR, encoding='utf-8').read(); assert '## MAIN625 · 泊位采台几何参考' in txt
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-berth-workface-main624.json'); assert sha(CONP).startswith('1925b2b64989')
BR = jl(os.path.join(W, 'data', 'build-report.json')); CK = jl(os.path.join(W, 'data', 'check-report.json')); assert CK['allPassed'] and CK['fbx']['sha256'] == BR['candidate']['sha256'] == sha(os.path.join(W, 'fbx', 'SM_NorthMouthGallery.fbx'))
DST = os.path.join(W14, 'candidate-berth-workface-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d in ('fbx', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
cp = lambda a, b: shutil.copyfile(a, os.path.join(BLD, *b.split('/')))
cp(os.path.join(W, 'fbx', 'SM_NorthMouthGallery.fbx'), 'fbx/SM_NorthMouthGallery.fbx')
for f in ('carve.json', 'build-report.json', 'check-report.json', 'check-bvh.json'): cp(os.path.join(W, 'data', f), 'data/' + f)
cp(os.path.join(W, 'frames', 'render-record-berth-wide.json'), 'data/render-record.json'); cp(os.path.join(W, 'turn', 'turn15.json'), 'data/turn15.json')
for f in ('workface_berth-wide_pair_720.png', 'workface_berth-wide_before_720.png', 'workface_berth-wide_after_720.png', 'workface_crop_3x.png'): cp(os.path.join(W, 'frames', f), 'views/' + f)
for f in ('turn_left15_marked_720.png', 'turn_right15_marked_720.png'): cp(os.path.join(W, 'turn', f), 'views/' + f)
for f in ('e1_carve.py', 'e2_sketch.py', 'f1_build.py', 'g1_check_bl.py', 'g2_check.py', 'i1_frames_bl.py', 'i2_pair.py', 'm1_turn_bl.py', 'm2_runs.py', 'm3_turn_fig.py', 'n1_package.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(os.path.join(HERE, 'README.md'), 'README.md')
CV = jl(os.path.join(W, 'data', 'carve.json')); NF0 = BR['base']['triangles']; order = list(BR['domain']['faces']) + list(range(NF0, NF0 + len(CV['triangles']) - len(BR['domain']['faces'])))
SCOPE = {'task': 'MAIN624', 'base': BR['base'], 'candidate': BR['candidate'], 'domainFaces': {'ordinals': BR['domain']['faces'], 'note': 'ordinal n = the n-th face of Transfer622/clear/NorthMouth.obj = the n-th triangle of the MAIN622 FBX'},
         'perimeterEdgesObjVertexIds': BR['domain']['perimeterEdgesObjVertexIds'], 'perimeterMarginM': BR['domain']['perimeterMarginM'],
         'newTriangles': [{'ordinal': int(o), 'replacesDomainFace': t['face'], 'cutter': t['cutter'] or 'bench left as it was', 'wall': t['wall'] if t['cutter'] else None, 'slot': t['slot']} for o, t in zip(order, CV['triangles'])],
         'newVertices': BR['newVertices'], 'movedInteriorVertex': BR['movedVertices'], 'outsideTheDomain': 'every face and vertex unchanged'}
json.dump(SCOPE, open(os.path.join(BLD, 'data', 'change-scope.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
BIND = {'task': 'MAIN624', 'asset': '/Game/World428/Mouth622/SM_NorthMouthGallery', 'from': 'fbx/SM_NorthMouthGallery.fbx', 'replaces': 'the MAIN622 north wall (candidate-north-mouth-surface-p0, FBX 7bd62f66)', 'slots': {'0 MI_W13_RockMass': '/Game/World428/RockStation614/MI_CavernNaturalPhoto', '1 MI_W11_CutFace': '/Game/World428/RockStation613/MI_CavernCut'},
        'collision': 'none authored; queries stay on the mother rock', 'lights': 'unchanged', 'rollback': 'import the MAIN622 FBX again (34854e92 package)'}
json.dump(BIND, open(os.path.join(BLD, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S = sha(os.path.join(DST, 'SHA256SUMS.txt')); TJ = jl(os.path.join(DST, 'data', 'turn15.json'))
H = {'schema': 'main624-handoff/1', 'task': 'MAIN624 + MAIN625 ART-WORLD-14 berth workface: a gap cut through the neat bench edges behind the red tank cap, offset flat cut faces meeting an irregular natural rock shoulder, one version', 'author': 'Claude', 'date': '2026-11-18',
     'contract': {'path': rel(CONP), 'sha256Prefix': '1925b2b64989'}, 'alsoFollowed': 'ArtRequests MAIN624 and MAIN625 (read last at file time %s) and Mouth624/workface-study (prompt, references, geometry.json)' % mt,
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_NorthMouthGallery.fbx', 'sha256': BR['candidate']['sha256'], 'triangles': BR['candidate']['triangles'], 'base': 'MAIN622 FBX 7bd62f66'}, 'attempts': 'one version'},
     'scope': {'domainFaces': len(BR['domain']['faces']), 'newTriangles': len(CV['triangles']), 'slots': BR['bySlot'], 'takenAwayM3': CK['checks']['volume']['takenAwayM3'], 'deepestM': CK['checks']['onlyTakesRockAway']['deepestBehindTheOldSurfaceM']},
     'frames': {'pair': 'views/workface_berth-wide_pair_720.png', 'light': 'CPU design light (design sun with the mother rock not casting, small ambient), same for both; not the game light'},
     'backup': {'segmentM': TJ['segment']['lengthM'], 'firstVisibleConnectionPointM': 82.5, 'blockers': {'reuse00': '2-34 m and 38 m', 'reuse03': '36 m and 40-62 m', '000': '64-80 m'}, 'turning': 'turning about the eye only reframes; the hidden stretches are the same at 0, -15 and +15 deg'},
     'forEngineering': {'E624-01': 'import 1226 triangles, two slots as MAIN622', 'E624-02': 'capture the berth at 720p and 1080p under the installed lights', 'E624-03': 'if the gap still does not read, the cause is light, not geometry; no light change this round', 'E624-04': 'the connection to the loader is hidden by reuse00, reuse03 and 000; turning the view does not change it'},
     'notDone': ['no engine import, no in-game frames', 'CPU frames use a design light and scale-matched procedural proxies', 'no light, equipment or buoy change']}
HP = os.path.join(W14, 'handoff-main624-berth-workface.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S); print('HANDOFF', rel(HP))
