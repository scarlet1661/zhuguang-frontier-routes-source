# Drum spin sample package (Claude): motion-drum-spin-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python e2_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'o\drum-spin-720.mp4', r'views\drum-spin-720.mp4'); cp(r'o\still-0.png', r'views\still-frame-720.png')
cp(r'o\unreal-drum-spin.json', r'data\unreal-drum-spin.json'); cp(r'o\spin.json', r'data\spin-report.json'); cp('params.json', r'data\params.json')
for f in ('e1_anim_bl.py', 'a0_scene.py', 'e2_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'mp4', sha(os.path.join(PK, 'views', 'drum-spin-720.mp4'))[:8])
