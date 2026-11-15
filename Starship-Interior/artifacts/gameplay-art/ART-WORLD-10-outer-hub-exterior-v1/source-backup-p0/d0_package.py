# ART-WORLD-10 candidate-decks-p0 (Claude, MAIN561 backup): freeze attempt 2 once - binding.json (per instance, rollback), attempts.json (why attempt 1 was
# dropped), then w6_freeze. Usage: python d0_package.py <attempt-2 work dir> <attempt-1 overview diff json>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-decks-p0'); TOP = WF.guard_top(LAB, ['## MAIN562', '## MAIN561'])          # MAIN562 = engineering-only (MAIN559 released); says Claude continues MAIN561 + the deck backup
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-10-outer-hub-exterior-main561.json'); CT = jl(CONP); DEST = CT['integrationDestination']
REP = jl(os.path.join(WORK, 'build-report.json')); TEX = jl(os.path.join(WORK, 'tex', 'tex-report.json')); assert REP['contract'] == sha(CONP) and REP['tileCm'] == 2400.0
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
for v in TEX['files'].values(): files['textures/' + v] = os.path.join(WORK, 'tex', v)
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('X0D_') and f.endswith('.png')); assert len(views) == 2, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
files['reports/build-report.json'] = os.path.join(WORK, 'build-report.json'); files['reports/tex-report.json'] = os.path.join(WORK, 'tex', 'tex-report.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['d0_build.py', 'd0_tex.py', 'd0_render.py', 'd0_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'd0_README_decks.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
MI = {'path': DEST + 'MI_W10_Deck', 'parent': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior', 'textures': {'BaseColor': 'textures/' + TEX['files']['BC'], 'ORM': 'textures/' + TEX['files']['ORM'], 'Normal': '/Engine/EngineMaterials/FlatNormal'},
      'scalars': {'Tint (linear)': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'import': {'BC': 'sRGB on, Default (DXT1), wrap', 'ORM': 'sRGB off, Masks (DXT1), wrap'},
      'brightness': 'BC median linear %s (installed preview GreyStructure 0.42); if the native apron reads too dark next to the pad, raise Tint uniformly - no texture change needed' % TEX['medianLinear']}
rows = [{'instance': p['instance'], 'piece': name, 'installed': {'activeAsset': p['activeAsset'], 'native': p['native'], 'source': p['source']}, 'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'suggestedAsset': DEST + 'Meshes/' + name, 'changedProperties': p['changedProperties']},
         'slots': [{'index': 0, 'slot': 'MI_W04_GreyStructure', 'candidate': MI['path']}], 'replace': 'north-only private override of this row (after industrial cloning); geometry identical - only the raw UV array differs; original collider unchanged',
         'rollback': 'drop the override: the row returns to %s (native sha %s) with MI_W04_GreyStructure' % (p['activeAsset'], p['native']['sha256'][:12])} for name, p in REP['pieces'].items()]
binding = {'schema': 'd0-binding/1', 'task': 'MAIN561 backup (independent of candidate-main-p0)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstance': MI, 'rows': rows}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
A1 = jl(sys.argv[2]); att = {'attempt1': A1, 'attempt2': {'tileCm': 2400, 'page': 'T_W10_Deck 1024 BC / ORM (own set, ~1.33 MiB)', 'overviewDiff': jl(os.path.join(WORK, 'overview-diff.json'))}, 'chosen': 2}
json.dump(att, open(os.path.join(WORK, 'attempts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['attempts.json'] = os.path.join(WORK, 'attempts.json')
man = {'package': 'ART-WORLD-10-outer-hub-exterior-v1/candidate-decks-p0', 'task': 'MAIN561 backup (Claude), independent', 'attempt': '2 of 2 (attempt 1 stopped: no normal-distance gain, see attempts.json)', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': binding['contract'], 'sourceDirectory': 'ART-WORLD-10-outer-hub-exterior-v1/source-backup-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'cost': {'newTriangles': 0, 'newTextureSets': 1, 'size': 1024, 'channels': ['BC', 'ORM'], 'approxMiBWithMips': TEX['approxGpuMiBWithMips'], 'privateMI': 1}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'd0_README_decks.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
