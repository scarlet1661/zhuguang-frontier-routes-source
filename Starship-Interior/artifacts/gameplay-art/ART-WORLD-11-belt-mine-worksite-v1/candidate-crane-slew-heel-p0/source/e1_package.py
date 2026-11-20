# MAIN708 package (Claude): candidate-crane-slew-heel-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python e1_package.py <work dir> <before mouth png> <pkg.building dir>
import sys, os, shutil, hashlib
WK, BEF, PK = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(a if os.path.isabs(a) else os.path.join(WK, a), os.path.join(PK, b))
for n in ('SM_W11_BeltYard_StorageYard_Fixed708', 'SM_W11_BeltYard_CraneSlew708'): cp(r'fx\fbx\%s.fbx' % n, r'fbx\%s.fbx' % n)
cp('sheet.png', r'views\three-pose-section.png'); cp(BEF, r'views\mouth_before_MAIN701_capture_720.png'); cp(r'm\mouth_after708_720.png', r'views\mouth_after708_CPU_720.png')
for a, b in ((r'h\heel.json', 'heel.json'), (r'h\heel.npz', 'heel.npz'), (r'fx\fbx-report.json', 'fbx-report.json'), (r'm\mouth.json', 'mouth.json'), ('params.json', 'params.json'), ('binding.json', 'binding.json')): cp(a, 'data\\' + b)
for f in ('a1_heel.py', 'b1_fbx.py', 'c1_mouth_bl.py', 'd1_sheet.py', 'e1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
