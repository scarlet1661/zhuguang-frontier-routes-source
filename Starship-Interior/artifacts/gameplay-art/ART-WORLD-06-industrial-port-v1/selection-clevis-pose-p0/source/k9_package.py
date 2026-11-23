# Clevis pose selection (Claude): package (no FBX this round) in <pkg>.building, SHA256SUMS, rename (freeze once).
# Usage: python -B k9_package.py <scratch clevis dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S = sys.argv[1]
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1'
PKG = os.path.join(GA, 'selection-clevis-pose-p0'); BLD = PKG + '.building'
assert not os.path.exists(PKG), 'frozen package exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'data', 'data/rejected', 'design', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
cp = lambda a, b: shutil.copy2(os.path.join(S, *a.split('/')), os.path.join(BLD, *b.split('/')))
for f in ('select-entry-720.png', 'select-counter-720.png', 'opt1-riser_entry_720.png', 'opt1-riser_counter_720.png', 'zoom-counter-4x.png', 'zoom-entry-8x.png'): cp('sheets/views/' + f, 'views/' + f)
for f in os.listdir(os.path.join(S, 'sheets', 'rejected')): cp('sheets/rejected/' + f, 'data/rejected/' + f)
for a, b in (('fit3/fit.json', 'data/fit.json'), ('fit3/fit-report.json', 'data/fit-report.json'), ('cmpF/metrics.json', 'data/metrics.json'), ('cmpF/compose-report.json', 'data/compose-report.json'),
             ('varF/build-report.json', 'data/build-report.json'), ('variants_final.json', 'data/variants.json'), ('pose1.json', 'data/pose-search-raise-and-tilt.json'),
             ('pose3.json', 'data/pose-search-forward-tilt.json'), ('pose4.json', 'data/pose-search-back-tilt.json'),
             ('varF/opt1_riser.npz', 'design/opt1_riser.npz'), ('local/clevis_local.npz', 'design/clevis_local.npz')): cp(a, b)
for f in ('k1_common.py', 'k2_fit.py', 'k3_clevis_local_bl.py', 'k4_pose.py', 'k5_build_bl.py', 'k6_compose.py', 'k7_metrics.py', 'k8_sheets.py', 'k9_package.py'): cp(f, 'source/' + f)
cp('README-selection.md', 'README.md')
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = os.path.join(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, hashlib.sha256(open(p, 'rb').read()).hexdigest()))
rows.sort(); open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(BLD, PKG); print('K9_PACKAGE_OK', hashlib.sha256(open(os.path.join(PKG, 'SHA256SUMS.txt'), 'rb').read()).hexdigest(), len(rows) + 1)
