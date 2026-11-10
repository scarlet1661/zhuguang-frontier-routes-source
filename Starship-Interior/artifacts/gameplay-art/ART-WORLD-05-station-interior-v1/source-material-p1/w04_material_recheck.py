# Handover helper (Claude, MAIN430): re-check the frozen ART-WORLD-04 candidate-material-p1 WITHOUT writing into it.
# Its own entry `w07_finish.py <root> <package> check` rewrites <package>/data/check.json (the README of that package wrongly calls it read-only). This helper
# copies the package to a temporary folder outside the repository, verifies the copy against the package's SHA256SUMS, runs the check on the copy, prints the
# result, optionally saves the report to a path you name, and removes the copy. The frozen package is only read.
# Usage: python w04_material_recheck.py <游戏 root> [report.json outside the package]
import sys, os, json, hashlib, shutil, subprocess, tempfile
G = sys.argv[1]; REPORT = sys.argv[2] if len(sys.argv) > 2 else None
PKG = os.path.join(G, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-04-outer-belt-v1', 'candidate-material-p1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
if REPORT: assert not os.path.abspath(REPORT).lower().startswith(os.path.abspath(PKG).lower()), 'the report must not be written into the frozen package'
before = sha(os.path.join(PKG, 'SHA256SUMS.txt')); tmp = tempfile.mkdtemp(prefix='w04mat_recheck_'); cp = os.path.join(tmp, 'candidate-material-p1')
try:
    shutil.copytree(PKG, cp); bad = [l.split('  ', 1)[1].strip() for l in open(os.path.join(cp, 'SHA256SUMS.txt'), encoding='utf-8') if l.strip() and sha(os.path.join(cp, l.split('  ', 1)[1].strip().replace('/', os.sep))) != l.split('  ', 1)[0]]
    r = subprocess.run([sys.executable, os.path.join(cp, 'source', 'w07_finish.py'), G, cp, 'check'], capture_output=True, text=True, encoding='utf-8', errors='replace'); rep = json.load(open(os.path.join(cp, 'data', 'check.json'), encoding='utf-8'))
    out = {'package': PKG, 'sha256sums': before, 'filesNotMatchingTheList': bad, 'checkExitCode': r.returncode, 'passed': rep['passed'], 'total': rep['total'], 'checks': rep['checks'], 'ranOn': 'a temporary copy outside the repository; the frozen package was only read'}
    if REPORT: json.dump(out, open(REPORT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('W04_MATERIAL_RECHECK %d/%d, files not matching the SHA list: %d, exit %d' % (rep['passed'], rep['total'], len(bad), r.returncode))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
assert sha(os.path.join(PKG, 'SHA256SUMS.txt')) == before
