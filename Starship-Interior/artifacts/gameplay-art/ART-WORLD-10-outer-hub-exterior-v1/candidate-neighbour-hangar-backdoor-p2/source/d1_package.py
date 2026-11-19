# MAIN654 packaging: re-check ArtRequests, verify both FBX (triangles), build candidate-neighbour-hangar-backdoor-p2.building, SHA256SUMS, rename, handoff.
# Usage: python d1_package.py <ArtRequests mtime>
import os, sys, json, shutil, hashlib, datetime, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); mt = lambda: datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S')
assert mt() == sys.argv[1], ('ArtRequests changed', mt()); assert '另开一个候选目录，只做这一处门洞' in open(AR, encoding='utf-8').read()
REP = jl(os.path.join(HERE, 'dr', 'door-report.json')); RR = jl(os.path.join(HERE, 'out', 'rnd', 'render-report.json'))
def ntri(p):
    d = K.read(p); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; return int((K.value(g.one('PolygonVertexIndex').props[0]) < 0).sum())
FB = {n: os.path.join(HERE, 'out', 'fbx', n + '.fbx') for n in ('SM_W10_NeighbourHangar_Grey', 'SM_W10_NeighbourHangar_Gallery_Grey')}
assert ntri(FB['SM_W10_NeighbourHangar_Grey']) == REP['replace']['SM_W10_NeighbourHangar_Grey']['trianglesAfter'] == 540
assert ntri(FB['SM_W10_NeighbourHangar_Gallery_Grey']) == REP['replace']['SM_W10_NeighbourHangar_Gallery_Grey']['trianglesAfter'] == 324
assert REP['clearPrismHits'] == 0 and REP['thresholdStepM'] == 0 and not REP['coplanarSameFacingOver1mm2'] and all(REP['identityOfUnchangedParts'].values())
ROOT = os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1'); DST = os.path.join(ROOT, 'candidate-neighbour-hangar-backdoor-p2'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'blend', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
for n in FB: cp('out/fbx/%s.fbx' % n, 'fbx/%s.fbx' % n)
for a, b in (('out/blend/NeighbourHangar_BackDoor.blend', 'blend/NeighbourHangar_BackDoor.blend'), ('dr/door-report.json', 'data/door-report.json'), ('out/rnd/render-report.json', 'data/render-report.json'), ('scn/scene.json', 'data/scene.json'),
             ('out/sheets/pair_bridge-eye_720.png', 'views/pair_bridge-eye_720.png'), ('out/sheets/door-section-plan.png', 'views/door-section-plan.png'), ('out/rnd/BD_bridge-eye_before.png', 'views/BD_bridge-eye_before.png'),
             ('out/rnd/BD_bridge-eye_after.png', 'views/BD_bridge-eye_after.png'), ('README.md', 'README.md'), ('a2_door.py', 'source/a2_door.py'), ('b1_export_render_bl.py', 'source/b1_export_render_bl.py'),
             ('c1_sheets.py', 'source/c1_sheets.py'), ('d1_package.py', 'source/d1_package.py')): cp(a, b)
L0 = jl(os.path.join(HERE, 'hg', 'layout.json'))
RL = {'what': 'MAIN654 incremental replacement list (same names, same pivot / transform / exporter / slots as the frozen P0 and P1)', 'transform': L0['transform'], 'pivotSiteM': L0['pivotSiteM'], 'collision': 'none (appearance greybox, operations closed)',
      'items': [{'replace': 'SM_W10_NeighbourHangar_Grey', 'with': 'fbx/SM_W10_NeighbourHangar_Grey.fbx', 'sha256': sha(FB['SM_W10_NeighbourHangar_Grey']), **REP['replace']['SM_W10_NeighbourHangar_Grey']},
                {'replace': 'SM_W10_NeighbourHangar_Gallery_Grey', 'with': 'fbx/SM_W10_NeighbourHangar_Gallery_Grey.fbx', 'sha256': sha(FB['SM_W10_NeighbourHangar_Gallery_Grey']), **REP['replace']['SM_W10_NeighbourHangar_Gallery_Grey']}],
      'slots': L0['slots'], 'rollback': 'mount the frozen P0 (6dfaa5f6) and P1 (00566c00) FBX again; nothing else changes',
      'inputs': {'scene': 'candidate-east-dock-head-p0/source/a1_scene.py', 'p0': 'candidate-neighbour-hangar-p0/source/a2_hangar.py (layout.json SHA-identical to the frozen data/layout.json)', 'p1': 'candidate-neighbour-hangar-berthside-p1/source/a3_gallery.py (gallery.json SHA-identical)'}}
json.dump(RL, open(os.path.join(BLD, 'data', 'replacement-list.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
assert mt() == sys.argv[1], 'ArtRequests changed during packaging'
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt'))
H = {'schema': 'main654-handoff/1', 'task': 'MAIN654 北辰 west neighbour hangar: the single back-wall opening from the short bridge (appearance greybox candidate)', 'author': 'Claude', 'date': '2026-11-18',
     'basis': "ArtRequests MAIN654 (read last at file time %s), user go-ahead 2026-11-18; no contract file" % sys.argv[1], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1}, 'replacement': RL['items'],
     'results': {'thresholdStepM': REP['thresholdStepM'], 'narrowestClearWidthM': REP['narrowestClearWidthM'], 'narrowestClearHeightM': REP['narrowestClearHeightM'], 'clearPrismHits': REP['clearPrismHits'], 'firstCollision': REP['firstCollision'],
                 'coplanarSameFacingOver1mm2': len(REP['coplanarSameFacingOver1mm2']), 'hangarClearDepthM': REP['hangarClearDepthM'], 'revealDepthM': REP['opening']['revealDepthM']},
     'backup': {k: v for k, v in REP['backupOutside'].items() if k != 'samples'}, 'view': RR['view'],
     'forEngineering': {'E654-01': 'isolated import of both replacement FBX at the P0 transform (no rotation, no collision); triangles 540 / 324, slots Structure / Dark / Panel',
                        'E654-02': 'same-camera capture from the short bridge (eye in data/render-report.json) before / after', 'E654-03': 'collision and the crew / rover walk through the opening, then the MAIN651 isolated routes end-to-end from the bridge',
                        'E654-04': 'optional: close the 0.30 m pocket between the outer frame and each parapet end'},
     'notDone': ['no collision, no engine import / capture', 'operations closed']}
HP = os.path.join(ROOT, 'handoff-main654-hangar-backdoor.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
