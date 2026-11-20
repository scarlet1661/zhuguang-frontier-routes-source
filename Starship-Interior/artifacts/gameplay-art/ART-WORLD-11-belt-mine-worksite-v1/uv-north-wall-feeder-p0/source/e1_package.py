# MAIN711 E711-03 package (Claude): uv-north-wall-feeder-p0.building (README written separately is kept) + SHA256SUMS. No mesh.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'o\feeder-uv-720.png', r'views\feeder-uv-720.png')
cp(r'o\uv0.json', r'data\uv0.json'); cp(r'o\uv-report.json', r'data\uv-report.json')
cp('bin_bridge_asset-uv0.patch', r'apply\bin_bridge_asset-uv0.patch')
for f in ('d1_uv_bl.py', 'a0_scene.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'uv0', sha(os.path.join(PK, 'data', 'uv0.json')))
