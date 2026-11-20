# Feeder711 Shipping fall review package (Claude): patch (new tool file, checked with git apply on a scratch folder), demo outputs, checks,
# sources -> review-feeder-fall-shipping-p0.building (README written separately) + SHA256SUMS. Usage: python d1_package.py <work> <pkg.building> <tools dir> <git>
import sys, os, shutil, hashlib, subprocess, py_compile
sys.dont_write_bytecode = True
WK, PK, TOOLS, GIT = sys.argv[1:5]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); REL = 'Starship-Unreal-Lab/Tools/RockStation613/'; name = 'feeder712_fall_review.py'
assert not os.path.exists(os.path.join(TOOLS, name)); assert os.path.exists(os.path.join(TOOLS, '..', 'Foundation574', 'check_views.py'))
text = open(os.path.join(WK, name), encoding='utf-8').read(); lines = text.splitlines(True)
patch = 'diff --git a/%s%s b/%s%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s%s\n@@ -0,0 +1,%d @@\n' % (REL, name, REL, name, REL, name, len(lines)) + ''.join('+' + l for l in lines)
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
os.makedirs(os.path.join(PK, 'apply'), exist_ok=True); open(os.path.join(PK, 'apply', 'feeder712-fall-review.patch'), 'w', encoding='utf-8', newline='\n').write(patch)
scr = os.path.join(WK, 'applycheck'); shutil.rmtree(scr, ignore_errors=True); os.makedirs(scr)
r = subprocess.run([GIT, 'apply', os.path.join(PK, 'apply', 'feeder712-fall-review.patch')], cwd=scr, capture_output=True, text=True); assert r.returncode == 0, r.stderr
got = os.path.join(scr, *REL.split('/'), name); assert open(got, encoding='utf-8').read() == text; py_compile.compile(got, cfile=got + 'c', doraise=True)
cp(name, 'apply\\' + name)
for f in ('crops-native.png', 'review.json', 'full-frames.txt'): cp(os.path.join('demoA', f), 'demo\\old-shipping-client-r2\\' + f)
cp(r'demoA1\review.json', r'checks\single-reference-frame-review.json'); cp(r'demoB\review.json', r'checks\cpu-loop-review.json'); cp(r'demoC\review.json', r'checks\synthetic-travelling-gap-review.json')
for f in ('b1_cpu_capture.py', 'b2_synthetic_gap.py', 'd1_package.py'): cp(f, 'source\\' + f)
L = []
for r_, _, fs in os.walk(PK):
    for fn in fs:
        if fn != 'SHA256SUMS.txt': p = os.path.join(r_, fn); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'patch lines', len(patch.splitlines()))
