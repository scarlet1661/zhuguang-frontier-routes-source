# Yard crane reach (Claude): analysis-yard-crane-reach-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('crane-reach-plan.png', r'views\crane-reach-plan.png')
for f in ('sweep.json', 'move.json', 'clear.json'): cp('tr\\' + f, 'data\\' + f)
cp('survey.json', r'data\survey.json'); cp('params.json', r'data\params.json')
for f in ('a1_survey.py', 'b1_reach_bl.py', 'c1_clear_bl.py', 'd1_plan.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
