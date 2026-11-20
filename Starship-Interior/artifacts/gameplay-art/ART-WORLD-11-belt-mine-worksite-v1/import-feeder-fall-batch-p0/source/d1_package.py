# Feeder711 fall batch package (Claude): copy sources into import-feeder-fall-batch-p0.building and write SHA256SUMS (README / apply / batch
# are written separately). Usage: python d1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
sys.dont_write_bytecode = True
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
os.makedirs(os.path.join(PK, 'source'), exist_ok=True)
for f in ('a1_batch.py', 'd1_package.py'): shutil.copyfile(os.path.join(WK, f), os.path.join(PK, 'source', f))
L = []
for r, _, fs in os.walk(PK):
    for fn in fs:
        if fn != 'SHA256SUMS.txt': p = os.path.join(r, fn); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
