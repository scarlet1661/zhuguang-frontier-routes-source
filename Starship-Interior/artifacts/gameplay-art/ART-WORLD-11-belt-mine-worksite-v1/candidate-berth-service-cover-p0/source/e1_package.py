# MAIN670 package (Claude): assemble candidate-berth-service-cover-p0.building (README written separately is kept), binding / rollback, SHA256SUMS.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'bld\fbx\SM_W11_BerthServiceCover.fbx', r'fbx\SM_W11_BerthServiceCover.fbx')
cp(r'est\berth-wide_before_720.png', r'views\berth-wide_before_720.png'); cp(r'est\berth-wide_after_720.png', r'views\berth-wide_after_720.png'); cp('review-sheet.png', r'views\review-sheet.png')
for a, b in (('sv\\survey.json', 'survey.json'), ('design.json', 'design.json'), ('est\\estimate.json', 'estimate.json'), ('bld\\build-report.json', 'build-report.json')): cp(a, 'data\\' + b)
for f in ('a1_survey_bl.py', 'b1_estimate.py', 'c1_build.py', 'd1_sheet.py', 'e1_package.py'): cp(f, 'source\\' + f)
R = json.load(open(os.path.join(WK, 'bld', 'build-report.json'), encoding='utf-8'))
B = {'site': 'belt_mine', 'newRow': dict(R['row'], asset='private, e.g. /Game/World428/Finish670/Meshes/SM_W11_BerthServiceCover', collision='NoCollision (display only; no query added)'),
     'fbx': {'path': R['candidate']['path'], 'sha256': R['candidate']['sha256'], 'triangles': R['triangles']},
     'slots': [{'index': 0, 'slot': 'MI_W04_GreyStructure', 'material': '/Game/World428/Finish568/MI_W13_MineDeck', 'use': 'cover plate'},
               {'index': 1, 'slot': 'MI_W04_GreyDark', 'material': '/Game/World428/Finish563/MI_W11_MineFrame', 'use': 'seat frame, seam bed, lift slots'}],
     'restsOn': 'deck belt_mine/009 (SM_W04_Mine_DeckNorth, top z -2.05 m); the display sits 0.4-1.2 cm proud, the deck collision stays the walking surface',
     'unchanged': ['deck 009 and its collision', 'berth pad, its yellow edge line and the lanes', 'gantry 000 and its rails', 'lights and exposure', 'desktop'],
     'rollback': 'remove the belt_mine/cover670 row and the private asset; nothing installed is modified'}
json.dump(B, open(os.path.join(PK, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
