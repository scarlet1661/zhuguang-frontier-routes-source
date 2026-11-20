# MAIN711 package (Claude): composite-north-wall-feeder-p0.building (README written separately is kept) + SHA256SUMS. No mesh deliverable.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'o2\composite-720.png', r'views\composite-720.png'); cp(r'o\composite-720.png', r'views\superseded\old-point5-draft-720.png')
for a, b in ((r'o2\compose.json', 'compose.json'), ('params711.json', 'params.json'), (r'o2\mesh.npz', 'proxy-mesh.npz'), (r'o\compose.json', r'superseded\old-point5-draft-compose.json')): cp(a, 'data\\' + b)
for f in ('a0_scene.py', 'c1_compose_bl.py', 'p_face_bl.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
