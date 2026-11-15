# ART-WORLD-13 candidate-decks-p0 (Claude, MAIN568 backup): freeze the backup item once - binding.json (own private MI on the reused, released T_W10_Deck page;
# per row installed -> candidate -> rollback with SHA), reports/attempt-views.json, then w6_freeze. Reused textures are referenced by path / SHA, never copied.
# Usage: python d3_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-decks-p0'); TOP = WF.guard_top(LAB, ['## MAIN569', '## MAIN568'])     # MAIN569 = engineering-only camera framing; says it does not interrupt MAIN568
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json'); CT = jl(CONP); DEST = '/Game/World428/Finish568/'
REP = jl(os.path.join(WORK, 'build-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); RR = jl(os.path.join(WORK, 'views', 'render-report.json'))
assert CHK['allPass'] and REP['contract']['sha256'] == sha(CONP)
REUSE = {}
for r in CT['reuse']:
    for k in ('T_W10_Deck_BC.png', 'T_W10_Deck_ORM.png', 'MI_W10_Deck.uasset'):
        if r['path'].endswith(k): assert sha(r['path']) == r['sha256'], k; REUSE[k] = {'path': rel(r['path']), 'sha256': r['sha256']}
assert len(REUSE) == 3
MI = {'path': DEST + 'MI_W13_MineDeck', 'parent': CT['materialParent'],
      'textures': {'BaseColor': {'asset': '/Game/World428/Finish561/Textures/T_W10_Deck_BC', 'releasedWith': 'MAIN564', 'sourcePng': REUSE['T_W10_Deck_BC.png']},
                   'ORM': {'asset': '/Game/World428/Finish561/Textures/T_W10_Deck_ORM', 'releasedWith': 'MAIN564', 'sourcePng': REUSE['T_W10_Deck_ORM.png']}, 'Normal': '/Engine/EngineMaterials/FlatNormal'},
      'scalars': {'Tint (linear)': RR['tintLinear'], 'RoughnessScale': RR['roughnessScale'], 'MetallicScale': 1.0, 'NormalStrength': 1.0},
      'reads': 'the same 6 m plates and 20 cm lipped joints as the 北辰 decks, in a warm ore-dusted tone (BC median linear 0.306 / 0.321 / 0.342 x Tint -> ~0.42 / 0.41 / 0.38, the installed deck brightness) and a little matter',
      'notTouched': {'MI_W10_Deck (北辰)': REUSE['MI_W10_Deck.uasset']}}
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
DELIVER = 'berth-north'
for s in ('before', 'after'): files['views/D3K_%s_%s.png' % (DELIVER, s)] = os.path.join(WORK, 'views', 'D3K_%s_%s.png' % (DELIVER, s))
att = {'rule': 'pixels whose largest channel step between before and after exceeds 6 / 12 (of 255); same camera, sun, exposure, released equipment and cut face in both', 'views': {}}
for v in ('berth-north', 'arrival', 'overview'):
    a = np.asarray(Image.open(os.path.join(WORK, 'views', 'D3K_%s_before.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(WORK, 'views', 'D3K_%s_after.png' % v)).convert('RGB')).astype(int); m = np.abs(a - b).max(2)
    att['views'][v] = {'px>6': int((m > 6).sum()), 'px>12': int((m > 12).sum()), 'max': int(m.max()), 'delivered': v == DELIVER}
att['note'] = 'one pair allowed for the backup: the contract berth view (decks near the ship); arrival / overview rendered for the record only'
json.dump(att, open(os.path.join(WORK, 'attempt-views.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['reports/attempt-views.json'] = os.path.join(WORK, 'attempt-views.json')
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['d3_build.py', 'd3_render.py', 'd3_check_bl.py', 'd3_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'd3_README_decks.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
rows = [{'instance': p['instance'], 'piece': name, 'assembly': p['assembly'], 'installed': {'activeAsset': p['activeAsset'], 'native': p['installed'], 'source': p['source']},
         'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'suggestedAsset': DEST + 'Meshes/' + name, 'changedProperties': p['changedProperties']},
         'slots': [{'index': 0, 'slot': p['slots'][0], 'candidate': MI['path']}],
         'replace': 'belt_mine-only private visual override of this row after the original scene is built; geometry identical (only the raw UV array differs: the old 4 m box projection x 1/6); original collider unchanged',
         'rollback': 'drop the override: the row returns to %s (native sha %s) with %s; nothing installed is deleted' % (p['activeAsset'], p['installed']['sha256'][:12], p['slots'][0])} for name, p in REP['pieces'].items()]
binding = {'schema': 'd3-binding/1', 'task': 'MAIN568 backup (independent of candidate-rocks-p0)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstance': MI,
           'meshImport': 'normals as authored, tangents as stored (UV directions unchanged); UV0 tiles (|u|, |v| <= 5.25)', 'newTextures': 'none (reuse first; the contract allowed one 1024 BC/ORM set, not needed)', 'rows': rows}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
cost = {'netAddedTriangles': 0, 'geometryChanges': False, 'newTextureSets': 0, 'reusedTextureMiB': 'T_W10_Deck 1024 BC/ORM already resident since MAIN564 (~1.33 MiB with mips); no new memory', 'privateMaterialInstances': 1,
        'limits': CT['limits']['backup'], 'texelScale': '24 m per UV unit on 1024 px -> 2.34 cm per texel (the 北辰 deck scale)', 'collision': 'none authored; originals kept'}
json.dump(cost, open(os.path.join(WORK, 'cost.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['cost.json'] = os.path.join(WORK, 'cost.json')
man = {'package': 'ART-WORLD-13-belt-mine-rocks-v1/candidate-decks-p0', 'task': 'MAIN568 backup (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': binding['contract'],
       'sourceDirectory': 'ART-WORLD-13-belt-mine-rocks-v1/source-backup-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True, 'cost': cost}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'd3_README_decks.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
