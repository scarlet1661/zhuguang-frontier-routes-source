# ART-K01-01 hull continuity prep (Claude, MAIN417 / MAIN418): freeze the read-only prep package. Copies the table, the README, the one range
# image and the check result from <out dir>, the scripts from <source dir>, and writes SHA256SUMS.txt. Refuses to overwrite an existing package and
# refuses to run when the top MAIN section of ArtRequests no longer asks for this delivery or the independent check did not pass.
# Usage: python k7_package.py <游戏 root> <source dir> <ART-K01-01 dir> <out dir> <package dir>
import sys, os, json, hashlib, shutil
G, SRC, ART, OUT, PKG = sys.argv[1:6]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
req = open(os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); i = req.index('## MAIN'); j = req.index('## MAIN', i + 1); top = req[i:j]
assert top.startswith('## MAIN418') and 'prep-hull-continuity' in top and '不换题' in top, 'the top MAIN section changed: read it again before freezing\n' + top[:200]
CK = json.load(open(os.path.join(OUT, 'checks.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] and CK['total'] >= 15, 'independent check not passed'
R = json.load(open(os.path.join(OUT, 'scope.json'), encoding='utf-8')); MK = json.load(open(os.path.join(OUT, 'mark-log.json'), encoding='utf-8'))
assert sha(os.path.join(OUT, 'range-on-original.png')) == MK['sha256'] and all(c['pass'] for c in R['checks'])
for t in ('scope.json', 'README.md', 'range-on-original.png', 'checks.json'):                       # the check must be newer than what it checked
    assert os.path.getmtime(os.path.join(OUT, 'checks.json')) >= os.path.getmtime(os.path.join(OUT, t)) - 1e-6, ('re-run k7_check after changing', t)
assert not os.path.exists(PKG), 'package exists: ' + PKG
SRCF = ['k1_fbx.py', 'k7_params.json', 'k7_scan.py', 'k7_table.py', 'k7_mark.py', 'k7_md.py', 'k7_check.py', 'k7_package.py']
os.makedirs(os.path.join(PKG, 'source'))
for f in ('README.md', 'scope.json', 'range-on-original.png', 'checks.json'): shutil.copyfile(os.path.join(OUT, f), os.path.join(PKG, f))
for f in SRCF: shutil.copyfile(os.path.join(SRC, f), os.path.join(PKG, 'source', f))
def ent(relp): p = os.path.join(G, relp.replace('/', os.sep)); return {'path': relp, 'sha256': sha(p)}
rows = R['blockFaces']['topFore']; T1 = R['blocks']['topFore']; T2 = R['blocks']['topAft']; O = {o['id']: o for o in R['materialOptions']['options']}
FB = json.load(open(os.path.join(G, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Exterior418', 'hull-continuity-scope-feedback.json'), encoding='utf-8'))
same = (FB['selectedBlock'] == 'topFore' and FB['selectedFaces'] == len(rows) and FB['sourceFaceRange'] == [min(r[0] for r in rows), max(r[0] for r in rows)]
        and FB['baseTriangleRange'] == [min(r[1] for r in rows), max(r[1] for r in rows)] and abs(FB['areaM2'] - T1['areaM2']) < 0.006)
assert same, 'the selected block differs from the draft engineering reviewed'
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs in os.walk(PKG) for f in fs)
MAN = {'task': 'MAIN417 / MAIN418 prep-hull-continuity', 'package': 'prep-hull-continuity', 'author': 'Claude', 'kind': 'read-only preparation: partition, face list, material cost, joint / UV / tangent lists; no installable asset',
       'dispatch': {'artRequestsTopSection': top.split('\n', 1)[0], 'artRequests': ent('Starship-Unreal-Lab/Docs/ArtRequests.md'), 'prompt': ent('Starship-Unreal-Lab/Automation/Evidence/Exterior418/claude-prompt.txt'),
                    'mainPrompt417': ent('Starship-Unreal-Lab/Automation/Evidence/Exterior417/claude-prompt.txt'), 'budgetContract': ent('Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-01-material-budget-main418.md'),
                    'draftFeedbackRead': [ent('Starship-Unreal-Lab/Automation/Evidence/Exterior418/hull-continuity-draft-feedback.json'), ent('Starship-Unreal-Lab/Automation/Evidence/Exterior418/hull-continuity-scope-feedback.json')]},
       'selected': {'block': 'topFore', 'faces': len(rows), 'areaM2': T1['areaM2'], 'slotNow': T1['slots'], 'role': 'hullPaint', 'sourceFaceRange': [min(r[0] for r in rows), max(r[0] for r in rows)],
                    'baseTriangleRange': [min(r[1] for r in rows), max(r[1] for r in rows)], 'mappingColumns': ['sourceFace', 'baseTriangle', 'slotNow', 'role'],
                    'mappingSha256': hashlib.sha256(json.dumps(rows, separators=(',', ':')).encode('utf-8')).hexdigest(), 'mappingRule': 'sha256 of json.dumps(scope.json blockFaces.topFore, separators=(",", ":")) in UTF-8',
                    'sameAsReviewedDraft': 'block, face count, both id ranges and the area equal Exterior418/hull-continuity-scope-feedback.json',
                    'material': 'R1: existing /Game/Exterior408/Materials/MI_K01Port through the existing hull slot mat_k01port; UV0 and material index only', 'newSlots': O['R1']['newSlots'], 'newTextures': O['R1']['newTextures']},
       'backup': {'block': 'topAft', 'faces': T2['faces'], 'status': 'borders and UV reuse prepared in this package; not proposed for production'},
       'notAWhitelist': ['topAft', 'stern', 'starboardAftVisible'],
       'flags': {'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'productionScopeApproved': False, 'meshOrTextureMade': False, 'frozenPackagesModified': False, 'personalSaveAccessed': False,
                 'gpuUsed': False, 'renders': 0, 'images': 1},
       'checks': {'independent': '%d of %d' % (CK['passed'], CK['total']), 'table': '%d of %d' % (sum(1 for c in R['checks'] if c['pass']), len(R['checks']))},
       'limitations': R['limitations'], 'files': [{'path': f, 'bytes': os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), 'sha256': sha(os.path.join(PKG, f.replace('/', os.sep)))} for f in files]}
json.dump(MAN, open(os.path.join(PKG, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(d, f), PKG).replace(os.sep, '/') for d, _, fs in os.walk(PKG) for f in fs)
open(os.path.join(PKG, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, f.replace('/', os.sep))), f) for f in files))
print('K7_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
for f in files: print('  %9d  %s' % (os.path.getsize(os.path.join(PKG, f.replace('/', os.sep))), f))
