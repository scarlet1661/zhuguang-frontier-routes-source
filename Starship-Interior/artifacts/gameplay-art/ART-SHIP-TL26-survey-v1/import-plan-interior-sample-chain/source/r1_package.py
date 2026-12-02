# TL26 import prep (Claude, read only): freeze the replacement table for SM_TL26_Interior_Sample (engineering's b3-g2 file -> rack faces B -> glove ports A ->
# wash drain A) once: <name>.building -> SHA256SUMS -> rename. Holds the Chinese table, a cumulative replacement.json (tl26-replacement/4 style), the check data
# and the scripts. No FBX is copied: the table points at the frozen package files.
# Usage: python -B r1_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
NAME = 'import-plan-interior-sample-chain'; PKG = j(ART, NAME); BLD = PKG + '.building'
assert not os.path.exists(PKG), 'frozen'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('data', 'source'): os.makedirs(j(BLD, d))
PK = ['candidate-b3-g2-glovebox-a', 'candidate-archive-cassette-faces-b', 'candidate-glovebox-glove-ports-a', 'candidate-prep-wash-drain-a']
bases = {}
for n in PK:
    p = j(ART, n); s = sha(j(p, 'SHA256SUMS.txt'))
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(p, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(p, *f.split('/'))) != h]; assert not bad, (n, bad)
    bases[n] = {'package': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/' + n, 'sha256sums': s}
assert bases['candidate-archive-cassette-faces-b']['sha256sums'].startswith('f9f940fa') and bases['candidate-glovebox-glove-ports-a']['sha256sums'].startswith('5548dc2f') and bases['candidate-prep-wash-drain-a']['sha256sums'].startswith('a8fd6c08')
CH = json.load(open(j(WORK, 'chain.json'), encoding='utf-8')); PA = json.load(open(j(WORK, 'parts.json'), encoding='utf-8')); VW = json.load(open(j(WORK, 'views.json'), encoding='utf-8'))
F = CH['files']; fin = F['candidate-prep-wash-drain-a']; eng = F['candidate-b3-g2-glovebox-a']
assert all(v['inSHA256SUMS'] for v in F.values()) and CH['final']['equalsComposedSteps'] and all(v['lostInFinal'] == 0 and v['removedComeBack'] == 0 for v in CH['survival'].values())
assert CH['engineeringAssembly']['after']['sha256'] == eng['sha256']
R = {'schema': 'tl26-replacement/4', 'batch': 'TL26 import prep: rack faces B + glove ports A + wash drain A (cumulative SM_TL26_Interior_Sample)', 'author': 'Claude', 'readOnly': True,
     'engineeringAssembly': {'evidence': 'Starship-Unreal-Lab/Automation/Evidence/TL26HelmSeatB7R1/selection.json (after)', 'SM_TL26_Interior_Sample': CH['engineeringAssembly']['after']},
     'bases': bases,
     'replace': [{'part': 'SM_TL26_Interior_Sample', 'node': 'SM_TL26_Interior_Sample',
                  'candidate': {'file': 'candidate-prep-wash-drain-a/fbx/SM_TL26_Interior_Sample.fbx', 'sha256': fin['sha256'], 'polygons': fin['polygons'], 'triangles': fin['triangles']},
                  'base': {'file': 'candidate-b3-g2-glovebox-a/fbx/SM_TL26_Interior_Sample.fbx', 'sha256': eng['sha256'], 'polygons': eng['polygons'], 'triangles': eng['triangles']},
                  'inheritsFrom': 'candidate-glovebox-glove-ports-a <- candidate-archive-cassette-faces-b <- candidate-b3-g2-glovebox-a (engineering)',
                  'steps': CH['steps'], 'survival': CH['survival'], 'netAgainstEngineering': CH['final']['vsEngineering'],
                  'skipIntermediates': 'import only the final file; the two intermediate files are contained in it polygon for polygon and need not be imported on their way',
                  'rollback': {'washOnly': 'candidate-glovebox-glove-ports-a/fbx/SM_TL26_Interior_Sample.fbx (keeps rack faces B + glove ports A)',
                               'washAndGloves': 'candidate-archive-cassette-faces-b/fbx/SM_TL26_Interior_Sample.fbx (keeps rack faces B)',
                               'all': 'candidate-b3-g2-glovebox-a/fbx/SM_TL26_Interior_Sample.fbx (= the file in the isolated assembly now)'}}],
     'add': [],
     'bindings': {'reissued': 'no difference in any of the three steps: node, single slot MI_TL26_Surface, UV layers UVMap + UV1, global settings', 'textures': 'no new texture or swatch', 'materials': 'no new material'},
     'mechanisms': 'unchanged; placements.json unchanged (none of the three packages ships one)',
     'collision': 'unchanged (archive_racks, prep_glovebox and prep_wash boxes of the b3 collision proposal)',
     'otherParts': {k: v for k, v in PA['parts'].items() if not v['same']},
     'views': VW,
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(R, open(j(BLD, 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for f in ('chain.json', 'unnamed.json', 'parts.json', 'views.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for f in ('r1_chain.py', 'r1_unnamed.py', 'r1_parts.py', 'r1_views.py', 'r1_package.py', 'b2_kit.py', 'k6_fbxio.py'): shutil.copy2(j(S, f), j(BLD, 'source', f))
shutil.copy2(j(S, 'README-import-plan.md'), j(BLD, 'README.md'))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG)
print('R1_PACKAGE_OK', sha(j(PKG, 'SHA256SUMS.txt')), len(rows) + 1)
