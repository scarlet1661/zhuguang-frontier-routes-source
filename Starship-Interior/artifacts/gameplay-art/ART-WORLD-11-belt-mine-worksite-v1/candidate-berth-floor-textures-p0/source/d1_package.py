# MAIN711 berth floor textures package (Claude): candidate-berth-floor-textures-p0.building (README written separately is kept) + SHA256SUMS.
# Usage: python d1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib, json
sys.dont_write_bytecode = True
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'tex\T_W14_BerthLayout_BC.png', r'textures\T_W14_BerthLayout_BC.png'); cp(r'tex\T_W14_BerthLayout_ORM.png', r'textures\T_W14_BerthLayout_ORM.png')
cp(r'o\predict-720.png', r'views\predict-720.png')
cp(r'tex\build.json', r'data\build.json'); cp('uv-samples.json', r'data\uv-samples.json'); cp('mip.json', r'data\mip-check.json'); cp(r'o\floor.json', r'data\predict-report.json'); cp('check.json', r'data\read-check.json'); cp('layout.json', r'data\layout-reviewed.json')
cp('berth_layout_material.py', r'apply\berth_layout_material.py')
for f in ('a0_scene.py', 'a1_build_tex.py', 'b2_predict_bl.py', 'c1_check.py', 'c3_mip.py', 'c4_uv.py', 'd1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for fn in fs:
        if fn != 'SHA256SUMS.txt': p = os.path.join(r, fn); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), {n: h[:8] for n, h in L if n.startswith('textures/')})
