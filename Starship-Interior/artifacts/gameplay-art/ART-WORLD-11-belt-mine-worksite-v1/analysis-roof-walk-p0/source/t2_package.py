# MAIN698 package (Claude): analysis-roof-walk-p0.building from the work dir (README written separately is kept) + SHA256SUMS.
# Usage: python t2_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
for f in ('roof-walk-section.png', 'roof-walk-plan.png', 'berth-wide_walk_720.png', 'berth-wide_walk_3x.png'): cp('out\\' + f, 'views\\' + f)
cp('review-sheet.png', r'views\review-sheet.png')
for f in ('roof-walk.json', 'step-check.json'): cp('out\\' + f, 'data\\' + f)
for f in ('m1_walk_bl.py', 'p1_path.py', 's1_section.py', 's2_step.py', 't1_sheet.py', 't2_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
