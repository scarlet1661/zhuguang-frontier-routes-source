# ART-WORLD-11 candidate-cutface-p0 (Claude, MAIN563 backup): freeze once - binding.json (row, slot, reused textures by path / SHA, rollback), then w6_freeze.
# Usage: python c1_package.py <work dir> <tint r,g,b>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK, TINT = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-cutface-p0'); TOP = WF.guard_top(LAB, ['## MAIN565 · 寂静中继完整外观范围就绪', '## MAIN564', '## MAIN563'])     # MAIN565 queues stage 4 after MAIN563; no change to MAIN563
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-belt-mine-worksite-main563.json'); CT = jl(CONP); DEST = CT['integrationDestination']; REP = jl(os.path.join(WORK, 'build-report.json')); assert REP['contract'] == sha(CONP)
RT = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'candidate-material-p1'); assert sha(os.path.join(RT, 'SHA256SUMS.txt')) == CT['reuse'][0]['sha256']
SUMS = {f: h for h, f in (l.rstrip('\n').split('  ', 1) for l in open(os.path.join(RT, 'SHA256SUMS.txt'), encoding='utf-8'))}; TEX = {k: 'textures/T_W04_Rock_%s.png' % k for k in ('BC', 'N', 'ORM')}
for v in TEX.values(): assert sha(os.path.join(RT, *v.split('/'))) == SUMS[v]
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('M1C_') and f.endswith('.png')); assert len(views) == 2, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
files['reports/build-report.json'] = os.path.join(WORK, 'build-report.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['c1_build.py', 'c1_render.py', 'c1_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'c1_README_cutface.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
MI = {'path': DEST + 'MI_W11_CutFace', 'parent': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior',
      'textures': {k: {'file': rel(os.path.join(RT, *v.split('/'))), 'sha256': SUMS[v], 'import': {'BC': 'sRGB on, Default (DXT1)', 'N': 'Normalmap (BC5), DirectX - no green flip', 'ORM': 'sRGB off, Masks (DXT1)'}[k]} for k, v in TEX.items()},
      'scalars': {'Tint (linear)': TINT, 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0},
      'note': 'reused, not copied: the MAIN429 rock set (not installed yet - imported once, ~2.67 MiB with mips: BC DXT1 + N BC5 + ORM DXT1 at 1024). Tint lifts the BC median (linear ~0.21) to a fresh-cut ~0.34 / 0.31 / 0.27, a little lighter than the weathered rock bodies'}
p = list(REP['pieces'].values())[0]; name = list(REP['pieces'])[0]
rows = [{'instance': p['instance'], 'piece': name, 'assembly': p['assembly'], 'installed': {'activeAsset': p['activeAsset'], 'native': p['installed'], 'source': p['source']},
         'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'suggestedAsset': DEST + 'Meshes/' + name, 'changedProperties': p['changedProperties']},
         'slots': [{'index': 0, 'slot': 'MI_W04_GreyDark', 'candidate': MI['path']}], 'replace': 'belt_mine-only private visual override of this row (after the original scene is built); geometry identical - only the raw UV array differs; original collider unchanged',
         'rollback': 'drop the override: the row returns to %s (native sha %s) with MI_W04_GreyDark' % (p['activeAsset'], p['installed']['sha256'][:12])}]
binding = {'schema': 'c1-binding/1', 'task': 'MAIN563 backup (independent of candidate-main-p0)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstance': MI, 'rows': rows}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
man = {'package': 'ART-WORLD-11-belt-mine-worksite-v1/candidate-cutface-p0', 'task': 'MAIN563 backup (Claude), independent', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': binding['contract'], 'sourceDirectory': 'ART-WORLD-11-belt-mine-worksite-v1/source-backup-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'cost': {'newTriangles': 0, 'newTextureSets': 0, 'reusedTextureSet': 'T_W04_Rock 1024 BC/N/ORM (MAIN429, by path / SHA)', 'privateMI': 1}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'c1_README_cutface.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
