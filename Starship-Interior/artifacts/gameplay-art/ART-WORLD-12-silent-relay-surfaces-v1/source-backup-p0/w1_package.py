# ART-WORLD-12 candidate-deckwreck-p0 (Claude, MAIN565 backup): freeze once - binding.json (row, slot, the main page textures by path / SHA, rollback), then w6_freeze.
# Usage: python w1_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-deckwreck-p0'); TOP = WF.guard_top(LAB, ['## MAIN566', '## MAIN565'])
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-12-silent-relay-surfaces-main565.json'); CT = jl(CONP); DEST = CT['integration']['destination']; REP = jl(os.path.join(WORK, 'build-report.json')); assert REP['contract'] == sha(CONP)
MAINPKG = os.path.join(HERE, '..', 'candidate-main-p0'); SUMS = {f: h for h, f in (l.rstrip('\n').split('  ', 1) for l in open(os.path.join(MAINPKG, 'SHA256SUMS.txt'), encoding='utf-8'))}
TEX = {k: 'textures/T_W12_Relay_%s.png' % k for k in ('BC', 'N', 'ORM')}
for v in TEX.values(): assert sha(os.path.join(MAINPKG, *v.split('/'))) == SUMS[v]
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('W1D_') and f.endswith('.png')); assert len(views) == 2, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
files['reports/build-report.json'] = os.path.join(WORK, 'build-report.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json'); files['reports/attempt-views.json'] = os.path.join(WORK, 'attempt-views.json')
SRC = ['w1_build.py', 'w1_render.py', 'w1_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'w1_README_deckwreck.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
MI = {'path': DEST + 'MI_W12_DeckWreck', 'parent': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior',
      'textures': {k: {'file': rel(os.path.join(MAINPKG, *v.split('/'))), 'sha256': SUMS[v], 'sharedWith': 'MAIN565 main (same page, imported once)'} for k, v in TEX.items()},
      'scalars': {'Tint (linear)': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'note': 'own private MI on the main page: no new texture; installable or revertible without the main MI'}
name, p = list(REP['pieces'].items())[0]
rows = [{'instance': p['instance'], 'piece': name, 'assembly': p['assembly'], 'installed': {'activeAsset': p['activeAsset'], 'native': p['installed'], 'source': p['source']},
         'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'suggestedAsset': DEST + 'Meshes/' + name, 'changedProperties': p['changedProperties']},
         'slots': [{'index': 0, 'slot': 'MI_W04_GreyStructure', 'candidate': MI['path']}], 'replace': 'silent_relay-only private visual override of this row; geometry identical (gap and broken edges kept) - only UV0 / tangents differ; original collider unchanged',
         'rollback': 'drop the override: the row returns to %s (native sha %s) with MI_W04_GreyStructure' % (p['activeAsset'], (p['installed'] or {}).get('sha256', '')[:12])}]
binding = {'schema': 'w1-binding/1', 'task': 'MAIN565 backup (independent)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstance': MI, 'rows': rows}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
man = {'package': 'ART-WORLD-12-silent-relay-surfaces-v1/candidate-deckwreck-p0', 'task': 'MAIN565 backup (Claude), independent', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': binding['contract'], 'sourceDirectory': 'ART-WORLD-12-silent-relay-surfaces-v1/source-backup-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'cost': {'newTriangles': 0, 'newTextureSets': 0, 'sharedTextureSet': 'T_W12_Relay (MAIN565 main page)', 'privateMI': 1}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'w1_README_deckwreck.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
