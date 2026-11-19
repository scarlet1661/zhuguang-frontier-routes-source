# MAIN680 package (Claude): stopped-door-junction-p0.building from the work dir (README written separately is kept), SHA256SUMS. Stop case: no display
# piece / binding / rollback. Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'cmp\haven-glass_before_720.png', r'views\haven-glass_before_720.png'); cp(r'cmp\haven-glass_after_720.png', r'views\haven-glass_after_720.png'); cp('door-junction-locator.png', r'views\door-junction-locator.png')
for a, b in (('sv\\survey.json', 'survey.json'), ('visibility.json', 'visibility.json'), ('tr\\trial.json', 'trial.json'), ('cmp\\composite.json', 'composite.json')): cp(a, 'data\\' + b)
for f in ('a1_survey_bl.py', 'b1_corbel_bl.py', 'c0_exr_bl.py', 'c1_composite.py', 'd1_locator.py', 'e1_package.py', 'k1_fbx.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
