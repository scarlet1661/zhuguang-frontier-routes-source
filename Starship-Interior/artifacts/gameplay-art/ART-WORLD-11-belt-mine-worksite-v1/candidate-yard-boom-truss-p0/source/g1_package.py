# MAIN701 package (Claude): candidate-yard-boom-truss-p0.building (README written separately is kept), binding, SHA256SUMS.
# Usage: python g1_package.py <work dir> <photo.png> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PH, PK = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(a if os.path.isabs(a) else os.path.join(WK, a), os.path.join(PK, b))
cp(r'tr\SM_W11_BeltYard_StorageYard_Truss701.fbx', r'fbx\SM_W11_BeltYard_StorageYard_Truss701.fbx')
cp(PH, r'views\mouth_before_720.png'); cp(r'tr\mouth_after_720.png', r'views\mouth_after_720.png'); cp(r'tr\elevation.png', r'views\elevation.png'); cp('review-sheet.png', r'views\review-sheet.png')
for f in ('truss.json', 'clearance.json', 'views.json', 'SM_W11_BeltYard_StorageYard_Truss701_readback.json'): cp('tr\\' + f, 'data\\' + f)
cp('params.json', r'data\params.json')
for f in ('c0_common.py', 'b1_truss_bl.py', 'c1_views.py', 'd1_clear_bl.py', 'e1_fbx.py', 'f1_sheet.py', 'g1_package.py'): cp(f, 'source\\' + f)
RB = json.load(open(os.path.join(WK, 'tr', 'SM_W11_BeltYard_StorageYard_Truss701_readback.json'))); J = json.load(open(os.path.join(WK, 'tr', 'truss.json')))
B = {'scope': '砾环 belt_mine/reuse02 yard crane boom only (MAIN701); isolated review',
     'source': {'fbx': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1/fbx/SM_W02_Meadow_StorageYard_LOD2.fbx', 'sha256': '8cc04894970d84be02b2161324fb7c386a9501ee36eea74a174f704f28f849f7', 'boomFaces': list(range(468, 480))},
     'newVisual': {'fbx': 'fbx/SM_W11_BeltYard_StorageYard_Truss701.fbx', 'sha256': sha(os.path.join(PK, 'fbx', 'SM_W11_BeltYard_StorageYard_Truss701.fbx')), 'triangles': RB['triangles'],
                   'faces0to899': 'LOD2 source faces, positions / normals / UVs / materials unchanged (read back)', 'faces900to971': 'new truss (lower chord 24, diagonals 48), slot 1',
                   'slots': ['MI_AGP006_StructureDark', 'MI_AGP006_HazardAmber', 'MI_AGP006_PaintGreen', 'MI_AGP006_RustPaint'], 'frame': 'same as the source batch: row-local = (raw.y, raw.x, raw.z) cm, Lcl Rotation (0, 0, 180)',
                   'suggestedAsset': 'private, e.g. /Game/World428/Reuse701/SM_W11_BeltYard_StorageYard_Truss701 (single LOD)',
                   'row': 'belt_mine/reuse02 keeps location (-6000, -10300, -215), axes and asset; set visualAsset to the private mesh; the shared /Game/World428/Reuse/SM_W02_Meadow_StorageYard (meadow) stays as is',
                   'forcedLod': 'row has forcedLod 3 (LOD index 2 of the shared mesh); the private mesh has one LOD (the LOD2 geometry + truss), so engineering sets the LOD use for it',
                   'collision': 'display only, no new collision'},
     'anchors': {'lowerChordHeelSiteM': J['lowerHeelSiteM'], 'lowerChordHeel': 'mast corner (wpart mast faces 48-59), embedded 0.9 m', 'endNodeSiteM': J['lowerEndSiteM'], 'closingMemberTo': 'top chord underside at s 0.95, 5 cm in',
                 'diagonalEnds': 'top chord underside s 0.04 / 0.40 / 0.76, lower chord s 0.22 / 0.58, ends 0.3 m into the members'},
     'unchanged': ['turret, rope, hook, container stacks and their positions', 'the meadow shared StorageYard mesh and materials', 'other belt_mine rows, lights, exposure'],
     'rollback': 'clear the visualAsset on belt_mine/reuse02 (back to the shared LOD2 display); nothing installed is modified'}
json.dump(B, open(os.path.join(PK, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'fbx', B['newVisual']['sha256'][:8])
