# K-01 representative case lid / latch study: stage in <name>.building, write SHA256SUMS, rename (freeze once). Analysis-only package (no FBX / binding).
# Usage: python case_package.py <work dir> <README>
import sys, os, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
FAM = os.path.dirname(HERE); WORK, README = sys.argv[1], sys.argv[2]
D = os.path.join(FAM, 'analysis-case-lid-p0.building'); assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('data', 'reports', 'views', 'source'): os.makedirs(os.path.join(D, s))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
G = os.path.join(WORK, 'g3')
cp(os.path.join(G, 'SM_CaseS1_LidLatch_Sample.npz'), 'data/SM_CaseS1_LidLatch_Sample.npz'); cp(os.path.join(G, 'geom-report.json'), 'reports/geom-report.json')
for f in ('render-diff.json',): cp(os.path.join(WORK, 'pkg', f), 'reports/' + f)
cp(os.path.join(WORK, 'r2', 'render-log.json'), 'reports/render-log.json'); cp(os.path.join(WORK, 'topology.json'), 'reports/topology.json'); cp(os.path.join(WORK, 'visible-pixels.json'), 'reports/visible-pixels.json')
for f in os.listdir(os.path.join(WORK, 'pkg', 'views')): cp(os.path.join(WORK, 'pkg', 'views', f), 'views/' + f)
for f in ('case_geom.py', 'case_render.py', 'case_topo.py', 'case_sheets.py', 'case_package.py', 'fbx_raw.py', 'views.json', 'idgroups.json'): cp(os.path.join(HERE, f), 'source/' + f)
cp(README, 'README.md')
rows = []
for root, _, files in os.walk(D):
    for f in files: p = os.path.join(root, f); rows.append((os.path.relpath(p, D).replace('\\', '/'), sha(p)))
rows.sort(); open(os.path.join(D, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(D, D[:-9]); print('CASE_FROZEN', len(rows) + 1, sha(os.path.join(D[:-9], 'SHA256SUMS.txt')))
