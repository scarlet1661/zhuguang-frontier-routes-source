# MAIN685 package (Claude): candidate-shore-power-reel-p0.building from the work dir (README written separately is kept), binding / rollback, SHA256SUMS.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'tr\SM_W08_ShorePowerReel.fbx', r'fbx\SM_W08_ShorePowerReel.fbx'); cp(r'tr\ShorePowerReel_source.blend', r'source\ShorePowerReel_source.blend')
cp(r'cmp\haven-glass_before_720.png', r'views\haven-glass_before_720.png'); cp(r'cmp\haven-glass_after_720.png', r'views\haven-glass_after_720.png'); cp('review-sheet.png', r'views\review-sheet.png')
for a, b in ((r'tr\trial.json', 'trial.json'), (r'cmp\composite.json', 'composite.json'), (r'sv\survey.json', 'survey.json')): cp(a, 'data\\' + b)
for f in ('a1_survey_bl.py', 'b1_reel_bl.py', 'c1_composite.py', 'd1_sheet.py', 'e1_package.py', 'k1_fbx.py'): cp(f, 'source\\' + f)
T = json.load(open(os.path.join(WK, 'tr', 'trial.json')))
B = {'scope': 'haven FreightHangar isolated review only (MAIN685 / MAIN686); not for install by default',
     'newVisual': {'asset': 'private, e.g. /Game/Wayfarer/Hangar685/Meshes/SM_W08_ShorePowerReel', 'fbx': 'fbx/SM_W08_ShorePowerReel.fbx', 'sha256': sha(os.path.join(PK, 'fbx', 'SM_W08_ShorePowerReel.fbx')), 'triangles': T['triangles'],
                   'locationWorldCm': [1250.0, -2400.0, -40.0], 'rotation': [0, 0, 0], 'scale': 1.0, 'parent': 'FreightHangar root wpart_00280 (identity: hangar local = world)',
                   'frame': 'same as the source batch parts: UE cm = FBX file coords x (100, -100, 100) + location; FBX UnitScaleFactor 1, Lcl Scaling 100, Lcl Rotation (0, 0, 180)',
                   'collision': 'NoCollision (wall-mounted display only)'},
     'slots': [{'index': 0, 'name': 'wmat_0009', 'use': 'bracket, hub, axle, plug holster', 'bindTo': 'the imported haven material of manifest wmat_0009'},
               {'index': 1, 'name': 'wmat_0011', 'use': 'back flange, open front flange (rim, 3 spokes, cap), plug', 'bindTo': 'the imported haven material of manifest wmat_0011'},
               {'index': 2, 'name': 'wmat_0002', 'use': 'cable coil, front turns, cable lead', 'bindTo': 'the imported haven material of manifest wmat_0002'}],
     'envelopeWorldCm': T['envelopeWorldCm'], 'wall': 'wpart_00281 inner face y -2400 (all wall-side faces 0.5 cm off it); MAIN686 patch X 1050..1440, Z -135..65',
     'plugGripAboveFloorCm': 117.5, 'clearancesM': {'portNameBoardBottom(z 180)': 1.6, 'column wpart_00299 (x 1777)': 3.7, 'K-01 bow': 20, 'floorStrip wpart_00347 (y -2250)': 'outside'},
     'unchanged': ['hangar walls, floor, sign board, lights, exposure', 'K-01, boarding path, berth, camera'],
     'rollback': 'remove the private reel actor / row; nothing installed is modified'}
json.dump(B, open(os.path.join(PK, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'fbx', sha(os.path.join(PK, 'fbx', 'SM_W08_ShorePowerReel.fbx'))[:8])
