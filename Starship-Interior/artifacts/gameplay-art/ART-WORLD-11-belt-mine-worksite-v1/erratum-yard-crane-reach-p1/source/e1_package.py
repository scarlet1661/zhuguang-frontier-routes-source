# MAIN702-p1 package (Claude): erratum-yard-crane-reach-p1.building (README written separately is kept) + SHA256SUMS.
# scene.json is the p0 whole-scene sweep, kept unchanged (accepted); m2_scene_bl.py is the p0 script, copied for reproducibility.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('errata.png', r'views\errata.png')
for f in ('erratum.json', 'heel.json', 'extra.json', 'scene.json'): cp(f, 'data\\' + f)
for f in ('m1_heel.py', 'm1b_extra.py', 'm2_scene_bl.py', 's1_errata.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
