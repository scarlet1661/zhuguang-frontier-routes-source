# belt_mine 004 bench visibility package (Claude): analysis-004-bench-visibility-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python c1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
sys.dont_write_bytecode = True
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('occlusion-720.png', r'views\occlusion-720.png'); cp('occl.json', r'data\occlusion.json'); cp('occl-samples.npz', r'data\occlusion-samples.npz'); cp('probe.json', r'data\bench-region-probe.json')
for f in ('a0_scene.py', 'a1_probe_bl.py', 'a2_occl_bl.py', 'b1_figure.py', 'c1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for fn in fs:
        if fn != 'SHA256SUMS.txt': p = os.path.join(r, fn); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
