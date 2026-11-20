# Stream fall sample package (Claude): motion-stream-fall-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python c2_package.py <work dir> <pkg.building dir> <chosen variant>
import sys, os, shutil, hashlib
sys.dont_write_bytecode = True
WK, PK, VAR = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(os.path.join('o', VAR, 'stream-fall-720.mp4'), r'views\stream-fall-720.mp4'); cp(os.path.join('o', VAR, 'frames', 'f0000.png'), r'views\first-frame-720.png')
cp(r'o\unreal-stream-fall.json', r'data\unreal-stream-fall.json'); cp(r'o\fall.json', r'data\fall-report.json'); cp('params.json', r'data\params.json'); cp('fit.json', r'data\trajectory-fit.json')
cp(os.path.join('o', VAR, 'arc-mp4.json'), r'data\arc-read-mp4.json')
for f in ('a0_scene.py', 'a1_fit.py', 'b1_fall_bl.py', 'b2_arc_read.py', 'c1_unreal.py', 'c2_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'mp4', sha(os.path.join(PK, 'views', 'stream-fall-720.mp4'))[:8])
