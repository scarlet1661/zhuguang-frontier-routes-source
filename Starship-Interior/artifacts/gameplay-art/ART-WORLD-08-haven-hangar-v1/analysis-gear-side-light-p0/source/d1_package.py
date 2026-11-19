# MAIN687 package (Claude): analysis-gear-side-light-p0.building from the work dir (README written separately is kept), SHA256SUMS.
# Usage: python d1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('gear-light-plan-section.png', r'views\gear-light-plan-section.png')
for a, b in ((r'lp\lightpaths.json', 'lightpaths.json'), (r'lp\sections.json', 'sections.json'), (r'lp\hullplan.json', 'hullplan.json'), (r'lamp\lamp.json', 'service-lamp.json'), (r'lamp\lamp-section.json', 'service-lamp-section.json'), ('gear-light-table.json', 'gear-light-table.json')): cp(a, 'data\\' + b)
for f in ('a1_lightpaths_bl.py', 'b1_lamp_bl.py', 'c0_hullplan.py', 'c1_sheet.py', 'd1_package.py', 'k1_fbx.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
