# Feeder711 fall cook entry (Claude): write the minimal patch (one new file Starship-Unreal-Lab/Tools/RockStation613/feeder711_fall_cook.py,
# repo root = the 游戏 checkout), check it with `git apply` on a scratch folder and compile. Usage: python c1_patch.py <tools dir> <new dir> <out patch> <scratch> <git>
import sys, os, subprocess, shutil, py_compile
sys.dont_write_bytecode = True
TOOLS, NEW, OUT, SCR, GIT = sys.argv[1:6]; REL = 'Starship-Unreal-Lab/Tools/RockStation613/'; name = 'feeder711_fall_cook.py'
assert not os.path.exists(os.path.join(TOOLS, name)), 'already in the tools folder'
for dep in ('playable_study.py', 'candidate_review.py', 'feeder711_rotor.py', 'feeder711_splash.py', 'feeder711_fall_batch.py', 'bin_bridge_batch.py'): assert os.path.exists(os.path.join(TOOLS, dep)), dep
text = open(os.path.join(NEW, name), encoding='utf-8').read(); lines = text.splitlines(True)
patch = 'diff --git a/%s%s b/%s%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s%s\n@@ -0,0 +1,%d @@\n' % (REL, name, REL, name, REL, name, len(lines)) + ''.join('+' + l for l in lines)
open(OUT, 'w', encoding='utf-8', newline='\n').write(patch)
shutil.rmtree(SCR, ignore_errors=True); os.makedirs(SCR)
r = subprocess.run([GIT, 'apply', '--check', '-v', OUT], cwd=SCR, capture_output=True, text=True); print(r.stdout, r.stderr); assert r.returncode == 0
r = subprocess.run([GIT, 'apply', OUT], cwd=SCR, capture_output=True, text=True); assert r.returncode == 0, r.stderr
got = os.path.join(SCR, *REL.split('/'), name); assert open(got, encoding='utf-8').read() == text
py_compile.compile(got, cfile=os.path.join(SCR, name + 'c'), doraise=True); print('PATCH_OK', len(patch.splitlines()), 'lines')
