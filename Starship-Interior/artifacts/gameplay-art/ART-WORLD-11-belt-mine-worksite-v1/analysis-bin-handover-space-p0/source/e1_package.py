# MAIN707 package (Claude): analysis-bin-handover-space-p0.building (README written separately is kept) + SHA256SUMS. No mesh.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('handover-plan.png', r'views\handover-plan.png'); cp('plan.png', r'views\occupancy-band.png')
cp('measure.json', r'data\measure.json'); cp('measure_path.npy', r'data\measure_path.npy'); cp('plan.npz', r'data\plan.npz')
for f in ('a1_plan.py', 'a2_measure.py', 'b1_sheet.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
