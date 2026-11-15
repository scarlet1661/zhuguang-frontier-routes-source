# ART-WORLD-07 candidate-visible-sign-weight-p0 (Claude, MAIN543): mapping + freeze. Usage: python g543_package.py <work root> "<accepted top prefix>"
# <work root>: var_600.json / var_700.json (g543_varfont.py), fill600.json (g543_fill_bl.py), fillcheck600.json, ftcheck600.json / ftcheck700.json
# (g543_freetype_check.py), a1/ (g543_build.py + views from g543_board.py), strokes600.json (g543_strokes.py), runtime-map.json (g543_runtime_map.py).
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
R, ACCEPT = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
TOP = F.guard_top(LAB, (ACCEPT,))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-sign-weight-main543.json'); CT = jl(CONP); CON_SHA = sha(CONP)
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['sources']]; assert all(s['matchesContract'] for s in srcs), [s for s in srcs if not s['matchesContract']]
B = jl(os.path.join(R, 'a1', 'build-report.json')); ST = jl(os.path.join(R, 'strokes600.json')); FC = jl(os.path.join(R, 'fillcheck600.json')); FT6 = jl(os.path.join(R, 'ftcheck600.json')); FT7 = jl(os.path.join(R, 'ftcheck700.json'))
assert B['totalTriangles'] <= 6000 and all(m['insideRectangle'] for m in B['meshes'].values()) and FT6['minIoU'] > .94
P541 = os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-visible-sign-p0'); M541 = jl(os.path.join(P541, 'data', 'state-mapping.json'))
also = {p: sha(os.path.join(GAME, *p.split('/'))) for p in ('Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1/candidate-visible-sign-p0/data/gate.json', 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1/candidate-visible-sign-p0/data/state-mapping.json',
        'Starship-Unreal-Lab/SourceData/RuntimeWorld/FBX/batch_021.fbx', 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-visible-greenhouse-sign-main541.json')}
os.makedirs(os.path.join(R, 'data'), exist_ok=True)
json.dump({'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-sign-weight-main543.json', 'sha256': CON_SHA}, 'sources': srcs, 'alsoRead': also}, open(os.path.join(R, 'data', 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
ROOT = '/Game/Wayfarer/Meadow541/GreenhouseSign/'; MI = 'Starship-Unreal-Lab/Content/Wayfarer/Runtime/World/Materials/MI_label_wpart_02322.uasset'; FONT = 'Starship-Unreal-Lab/SourceData/RuntimeWorld/NotoSansSC.ttf'; M = B['meshes']
mapping = {'schema': 'g543-state-mapping/1', 'replaces': {'package': 'candidate-visible-sign-p0 (MAIN541, Thin)', 'note': 'same four asset names, same common origin, same visibility table; only the glyph geometry (weight) differs'},
           'stateField': 'economy.frontier.phase', 'assets': {k: {'asset': ROOT + m['asset'], 'fbx': m['fbx'], 'fbxSha256': m['sha256'], 'text': m['text'], 'triangles': m['triangles'], 'previousFbxSha256(MAIN541)': M541['assets'][k]['fbxSha256']} for k, m in M.items()},
           'assembly': M541['assembly'] | {'font': {'path': FONT, 'sha256': sha(os.path.join(GAME, *FONT.split('/'))), 'instance': 'wght 600 of the installed variable font (default 100); normalised 0.625, after avar 0.67', 'outlineDilation': 'none'},
                                          'material': {'slot0': '/Game/Wayfarer/Runtime/World/Materials/MI_label_wpart_02322', 'sha256': sha(os.path.join(GAME, *MI.split('/')))}},
           'visibility': M541['visibility'], 'copy': CT['main']['copy'], 'rule': M541['rule'], 'unchanged': M541['unchanged'],
           'rollback': 'swap the four FBX back to the MAIN541 ones (SHA listed per asset) or remove / hide the four components; no shared asset, material or source file was modified', 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(mapping, open(os.path.join(R, 'data', 'state-mapping.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
board = os.path.join(R, 'a1', 'views', 'W07S_greenhouse-sign-weight_states_720.png'); assert Image.open(board).size == (1280, 720)
files = {('fbx/%s.fbx' % m['asset']): os.path.join(R, 'a1', 'fbx', m['asset'] + '.fbx') for m in M.values()}
for m in M.values(): assert sha(files['fbx/%s.fbx' % m['asset']]) == m['sha256']
files |= {'data/state-mapping.json': os.path.join(R, 'data', 'state-mapping.json'), 'data/build-report.json': os.path.join(R, 'a1', 'build-report.json'), 'data/stroke-budget.json': os.path.join(R, 'strokes600.json'),
          'data/fill-check-wght600.json': os.path.join(R, 'fillcheck600.json'), 'data/freetype-check-wght600.json': os.path.join(R, 'ftcheck600.json'), 'data/freetype-check-wght700-instancer-validation.json': os.path.join(R, 'ftcheck700.json'),
          'data/board.json': os.path.join(R, 'a1', 'views', 'W07S_greenhouse-sign-weight_states_720.json'), 'data/sources.json': os.path.join(R, 'data', 'sources.json'), 'views/W07S_greenhouse-sign-weight_states_720.png': board,
          'backup/runtime-state-map.json': os.path.join(R, 'runtime-map.json'), 'source/var_600.json': os.path.join(R, 'var_600.json'), 'source/fill600.json': os.path.join(R, 'fill600.json')}
files |= {'source/' + f: os.path.join(HERE, f) for f in ('g543_varfont.py', 'g543_fill_bl.py', 'g543_fillcheck.py', 'g543_freetype_check.py', 'g543_build.py', 'g543_strokes.py', 'g543_board.py', 'g543_runtime_map.py', 'g543_package.py', 'w07c_scene.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-g543.md')}
man = {'package': 'ART-WORLD-07-meadow-identity-v1/candidate-visible-sign-weight-p0', 'task': 'MAIN543 greenhouse sign glyph weight: same installed variable font at wght 600 (no dilation), same layout; backup runtime state map', 'contract': {'sha256': CON_SHA}, 'dispatch': TOP,
       'weight': {'delivered': 600, 'fallback700': 'not built (600 met the stroke target; 700 only shrinks counters further) - its instance was used only to validate the instancer against FreeType'},
       'triangles': {k: m['triangles'] for k, m in M.items()} | {'total': B['totalTriangles']}, 'strokes': {'belowThreshold': '%d / %d' % (ST['belowThreshold']['count'], ST['belowThreshold']['of']), 'cm': ST['strokeCmRange'], 'worst': {k: ST['worst'][k] for k in ('stand', 'char', 'criticalStrokePx')}},
       'attempt': '1 of 2', 'images': 1, 'newTextures': 0, 'newMaterials': 0, 'collision': 0, 'castShadow': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-visible-sign-weight-p0'), files, man, os.path.join(HERE, 'README-g543.md')); print('G543_PACKAGE_OK', n, 'files SHA256SUMS', s)
