# write SHA256SUMS.txt (sorted relative paths, LF, two spaces) for a .building package, then rename it to the final name.
# Usage: python r24_freeze.py <building dir>
import os, sys, hashlib
B = sys.argv[1]; assert B.endswith('.building'); F = B[:-len('.building')]; assert not os.path.exists(F)
rows = []
for dp, dn, fn in os.walk(B):
    assert '__pycache__' not in dn, dp
    for f in fn:
        if f == 'SHA256SUMS.txt': continue
        p = os.path.join(dp, f); rows.append((os.path.relpath(p, B).replace('\\', '/'), hashlib.sha256(open(p, 'rb').read()).hexdigest()))
rows.sort(); open(os.path.join(B, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(B, F); print('files', len(rows), 'SHA256SUMS', hashlib.sha256(open(os.path.join(F, 'SHA256SUMS.txt'), 'rb').read()).hexdigest()); print(F)
