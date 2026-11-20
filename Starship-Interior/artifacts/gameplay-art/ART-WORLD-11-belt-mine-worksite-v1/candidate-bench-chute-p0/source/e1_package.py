# MAIN706 package (Claude): candidate-bench-chute-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python e1_package.py <work dir> <photo png> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PH, PK = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(a if os.path.isabs(a) else os.path.join(WK, a), os.path.join(PK, b))
cp(r'fx\fbx\SM_W11_BenchChute706.fbx', r'fbx\SM_W11_BenchChute706.fbx')
cp(PH, r'views\berth-wide_before_720.png'); cp(r'tr\berth-wide_after_720.png', r'views\berth-wide_after_720.png'); cp(r'tr\review-sheet.png', r'views\review-sheet.png')
for a, b in (('local.json', 'survey.json'), ('params.json', 'params.json'), (r'tr\build.json', 'build.json'), (r'fx\build-report.json', 'build-report.json'), ('binding.json', 'binding.json'), (r'tr\mesh.npz', 'mesh-site.npz')):
    cp(a, 'data\\' + b)
for f in ('a1_local_bl.py', 'b1_build_bl.py', 'c1_fbx.py', 's2_sheet.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
