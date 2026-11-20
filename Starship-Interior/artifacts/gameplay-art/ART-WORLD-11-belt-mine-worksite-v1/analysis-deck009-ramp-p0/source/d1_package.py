# MAIN711 009 ramp fallback package (Claude): analysis-deck009-ramp-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python d1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
sys.dont_write_bytecode = True
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('section.png', r'views\section-x-50.png'); cp('exposure.json', r'data\exposure.json'); cp('site.json', r'data\site-edge.json')
for f in ('a1_site.py', 'b1_probe_bl.py', 'c1_section.py', 'd1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
