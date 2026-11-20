# north-wall624 bench side light package (Claude): light-north-wall-bench-sidelight-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python c1_package.py <work dir> <pkg.building dir> <baseline frame>
import sys, os, shutil, hashlib, json
sys.dont_write_bytecode = True
WK, PK, BASE = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(a if os.path.isabs(a) else os.path.join(WK, a), os.path.join(PK, b))
cp(BASE, r'views\before-720.png'); cp(r'o\stepW-720.png', r'views\after-cpu-simulation-720.png')
cp('lamp.json', r'data\lamp.json'); cp(r'o\light.json', r'data\light-report.json'); cp('base.json', r'data\calibration.json'); cp('risers.json', r'data\bench-faces.json'); cp('variants.json', r'data\mount-trials.json')
for f in ('a0_scene.py', 'a1_risers_bl.py', 'b1_base_bl.py', 'b2_light_bl.py', 'c1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for fn in fs:
        if fn != 'SHA256SUMS.txt': p = os.path.join(r, fn); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'before==frame', sha(os.path.join(PK, 'views', 'before-720.png')) == sha(BASE))
