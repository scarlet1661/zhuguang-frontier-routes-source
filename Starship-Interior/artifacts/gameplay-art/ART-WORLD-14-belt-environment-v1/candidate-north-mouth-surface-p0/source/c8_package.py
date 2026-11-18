# MAIN622 packaging: re-check ArtRequests / contract, build candidate-north-mouth-surface-p0.building, SHA256SUMS, rename (with retries), handoff.
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, 'w'); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
W14 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
txt = open(AR, encoding='utf-8').read(); assert '## MAIN622 · 采巷净空修正与双档实拍' in txt and '## MAIN623 · 母岩洞沿原生读回与可见范围' in txt
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mine-mouth-surface-main622.json'); assert sha(CONP).startswith('b2fe7d57978e')
CK = jl(os.path.join(W, 'data', 'check-report.json')); assert CK['allPassed']; BR = jl(os.path.join(W, 'data', 'build-report.json')); assert sha(os.path.join(W, 'fbx', 'SM_NorthMouthGallery.fbx')) == BR['candidate']['sha256'] == CK['fbx']['sha256']
DST = os.path.join(W14, 'candidate-north-mouth-surface-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d in ('fbx', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
cp = lambda a, b: shutil.copyfile(a, os.path.join(BLD, *b.split('/')))
cp(os.path.join(W, 'fbx', 'SM_NorthMouthGallery.fbx'), 'fbx/SM_NorthMouthGallery.fbx')
for f in ('slot-face-table.json', 'build-report.json', 'check-report.json'): cp(os.path.join(W, 'data', f), 'data/' + f)
cp(os.path.join(W, 'frames', 'frame-metrics.json'), 'data/frame-metrics.json'); cp(os.path.join(W, 'frames', 'render-record-approach-near-berth-wide.json'), 'data/render-record.json'); cp(os.path.join(W, 'boulder-019.json'), 'data/boulder-019.json')
for f in ('north-wall_approach-near_pair_720.png', 'north-wall_berth-wide_pair_720.png'): cp(os.path.join(W, 'frames', f), 'views/' + f)
cp(os.path.join(W, 'boulder-019_734m.png'), 'views/boulder-019_734m.png')
for f in ('c1_build.py', 'c2_check.py', 'c3_frames_bl.py', 'c4_pairs.py', 'c5_metrics.py', 'c6_boulder_bl.py', 'c7_boulder_fig.py', 'c8_package.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(os.path.join(HERE, 'README.md'), 'README.md')
CON = jl(CONP); ASM = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json')
BIND = {'task': 'MAIN622', 'asset': '/Game/World428/Mouth622/SM_NorthMouthGallery', 'from': 'fbx/SM_NorthMouthGallery.fbx', 'replaces': 'the engineering\'s private grey mesh of the same name (Transfer622/clear/asset.json, one slot M_BlockoutGrey)',
        'slots': {'0 MI_W13_RockMass': CON['required']['materials'][0]['asset'], '1 MI_W11_CutFace': CON['required']['materials'][1]['asset']}, 'collision': 'none authored; keep the query surface off as engineering has it', 'lights': 'unchanged',
        'importLikeTheMotherRock': 'same axis conversion and unit as /Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock (the FBX is written on its template)',
        'rollback': 'mount the engineering\'s grey mesh again; the mother rock and every assembly row are untouched', 'assemblyReadOnly': {'path': rel(ASM), 'sha256': sha(ASM)}}
json.dump(BIND, open(os.path.join(BLD, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S = sha(os.path.join(DST, 'SHA256SUMS.txt')); FM = jl(os.path.join(DST, 'data', 'frame-metrics.json')); BO = jl(os.path.join(DST, 'data', 'boulder-019.json')); TB = jl(os.path.join(DST, 'data', 'slot-face-table.json'))
H = {'schema': 'main622-handoff/1', 'task': 'MAIN622 ART-WORLD-14 continuous north wall: natural / cut slots and UV0 on the engineering\'s cleared 1044-triangle wall, one independent FBX', 'author': 'Claude', 'date': '2026-11-18',
     'contract': {'path': rel(CONP), 'sha256Prefix': 'b2fe7d57978e'}, 'alsoFollowed': 'ArtRequests MAIN622 and MAIN623 (read last at file time %s): MAIN623 keeps Claude on the MAIN622 UV / slot work and the 019 backup' % mt,
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_NorthMouthGallery.fbx', 'sha256': BR['candidate']['sha256'], 'triangles': 1044, 'slots': ['MI_W13_RockMass', 'MI_W11_CutFace']}, 'attempts': 'one version'},
     'slots': TB['counts'], 'uv0': 'mother rock rule: box projection by the dominant axis in site metres, 1260 m (natural) / 16 m (cut) per unit', 'checks': {'report': 'data/check-report.json', 'passed': True},
     'frames': {'approach-near (734 m)': {'pair': 'views/north-wall_approach-near_pair_720.png', **FM['approach-near']}, 'berth-wide': {'pair': 'views/north-wall_berth-wide_pair_720.png', **FM['berth-wide']}, 'firstViewThatDoesNotRead': 'berth-wide: the benches stay at about 15 / 255 luma; light, not material'},
     'backup': {'figure': 'views/boulder-019_734m.png', 'data': 'data/boulder-019.json', 'seated': 'embedded about 1.47 m in the mother rock floor (3 vertices inside)', 'trussHiddenPx': BO['screen']['pixelsTrussHiddenByRock019'], 'trussVisiblePx': BO['screen']['pixelsTrussVisible']},
     'forEngineering': {'E622-01': 'import 1044 triangles, two slots bound to MI_CavernNaturalPhoto / MI_CavernCut, like the mother rock', 'E622-02': 'capture 734 m and 2.04 km to see the photo running across the joint with the mother rock', 'E622-03': 'berth stays dark (about 15 / 255): slots do not read there without a light change, not done this round', 'E622-04': 'phase map is laid in the mother rock UV space; check it does not repeat oddly on the wall'},
     'notDone': ['no engine import, no in-game frames', 'CPU frames use scale-matched procedural proxies for the two materials', 'no light change (berth stays dark)']}
HP = os.path.join(W14, 'handoff-main622-north-mouth-surface.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S); print('HANDOFF', rel(HP))
