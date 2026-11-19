# MAIN675 package (Claude): stopped-pickup-head-p0.building from the work dir (README written separately is kept), SHA256SUMS. No FBX / editable source
# / transform (stop case); the greybox triangles stay a work file. Usage: python f1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'cmp\berth-wide_before_720.png', r'views\berth-wide_before_720.png'); cp(r'cmp\berth-wide_after_720.png', r'views\berth-wide_after_720.png')
cp(r'out\pickup-section-x-171.png', r'views\pickup-section-x-171.png'); cp(r'out\pickup-breakpoint-sheet.png', r'views\pickup-breakpoint-sheet.png')
for a, b in (('sv\\survey.json', 'survey.json'), ('ev\\build-eval.json', 'build-eval.json'), ('out\\contact-geometry.json', 'contact-geometry.json'), ('receiver-compare.json', 'receiver-compare.json'),
             ('ev\\rock-section-x-170.987.json', 'rock-section-x-170.987.json')): cp(a, 'data\\' + b)
for f in ('a1_survey_bl.py', 'b1_build_eval_bl.py', 'c1_composite.py', 'd1_section_sheet.py', 'e1_rocksec_bl.py', 'f1_package.py'): cp(f, 'source\\' + f)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'parts.npz (not delivered)', sha(os.path.join(WK, 'ev', 'parts.npz')))
