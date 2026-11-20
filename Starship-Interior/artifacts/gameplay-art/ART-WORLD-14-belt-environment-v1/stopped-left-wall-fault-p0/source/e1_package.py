# MAIN700 package (Claude): stopped-left-wall-fault-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python e1_package.py <work dir> <photo.png> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PH, PK = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(a if os.path.isabs(a) else os.path.join(WK, a), os.path.join(PK, b))
cp(PH, r'views\approach-near_real_before_720.png')
for f in ('approach-near_grey_before_720.png', 'approach-near_grey_after_720.png', 'approach-near_real-ratio_after_720.png', 'section.png'): cp('tr\\' + f, 'views\\' + f)
cp('review-sheet.png', r'views\review-sheet.png')
for f in ('fault.json', 'views.json'): cp('tr\\' + f, 'data\\' + f)
cp('params.json', r'data\params.json')
json.dump({'scope': 'Automation/Evidence/LeftFace699/face-scope.json (107 faces, 29 locked perimeter edges, source Foreground660 SM_MineRock_Foreground.fbx ca628594...)',
           'camera': 'MAIN698 approach-near: site eye (734.25, -6.07, 7.17) m, fw (-0.9795, 0.1412, -0.1434), fovH 52',
           'starDirectionSite': [0.8882, -0.1774, 0.4238], 'starToViewAxisDeg': 17.1, 'scopeDepthM': [432.9, 506.7], 'pxPerMetre': [2.59, 3.03],
           'scopeNormal': 'area-weighted (0.897, 0.437, -0.067); n.star p50 0.658, n.view p50 0.732', 'silhouette': 'interior patch, perimeter locked',
           'note': 'same pre-check that predicted MAIN610 / MAIN619 (star near the view axis + interior frontal patch + < 3 px/m)'},
          open(os.path.join(PK, 'data', 'precheck.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for f in ('c0_common.py', 'b1_fault_bl.py', 'c1_views.py', 's1_sheet.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
