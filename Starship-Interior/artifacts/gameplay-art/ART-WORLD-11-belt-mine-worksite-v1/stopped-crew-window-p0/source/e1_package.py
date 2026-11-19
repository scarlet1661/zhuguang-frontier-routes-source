# MAIN681 package (Claude): stopped-crew-window-p0.building from the work dir (README written separately is kept), SHA256SUMS. Stop case: no display
# piece / binding / delta / rollback. Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('window-occlusion-sheet.png', r'views\window-occlusion-sheet.png')
cp(r'grey\grey_berth-wide_before_720.png', r'views\grey_berth-wide_before_720.png'); cp(r'grey\grey_berth-wide_after_720.png', r'views\grey_berth-wide_after_720.png')
for a, b in (('window-read.json', 'window-read.json'), ('roles.json', 'roles-grid.json'), (r'grey\grey-report.json', 'grey-report.json')): cp(a, 'data\\' + b)
for f in ('w1_window.py', 'r1_grey_bl.py', 'r2_roles_bl.py', 'd1_occlusion.py', 'e1_package.py', 'm1_common.py', 'm1_render.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
