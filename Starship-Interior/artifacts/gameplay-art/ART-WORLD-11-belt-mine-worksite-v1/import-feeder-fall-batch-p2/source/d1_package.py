# Feeder711 fall cook entry package (Claude): import-feeder-fall-batch-p2.building (README written separately is kept) + SHA256SUMS.
# Usage: python d1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
sys.dont_write_bytecode = True
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('feeder711-fall-cook.patch', r'apply\feeder711-fall-cook.patch'); cp(r'new\feeder711_fall_cook.py', r'apply\feeder711_fall_cook.py')
cp(r'test\test_cook.py', r'test\test_cook.py'); cp('dry-run.json', r'test\dry-run.json')
for f in ('c1_patch.py', 'd1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for fn in fs:
        if fn != 'SHA256SUMS.txt': p = os.path.join(r, fn); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
