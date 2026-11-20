# MAIN710 package (Claude): analysis-feeder-composition-scale-p0.building (README written separately is kept) + SHA256SUMS. No mesh.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('overlay-720.png', r'views\overlay-720.png'); cp('points-table.png', r'views\points-table.png')
for a, b in (('points-table.csv', 'points-table.csv'), (r'pl\plan.json', 'plan.json'), ('survey.json', 'survey.json'), ('params.json', 'params.json')): cp(a, 'data\\' + b)
for f in ('a1_survey_bl.py', 'b1_plan_bl.py', 's2_overlay.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
