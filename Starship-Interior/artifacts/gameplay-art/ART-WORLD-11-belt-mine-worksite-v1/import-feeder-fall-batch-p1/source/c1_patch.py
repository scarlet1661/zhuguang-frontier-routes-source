# Feeder711 two-launch batch (Claude): write the combined minimal patch (repo root = the 游戏 checkout, paths Starship-Unreal-Lab/Tools/RockStation613):
# bin_bridge_asset.py gets the 3-line batch split (as delivered text-only in p0), bin_bridge_batch.py and feeder711_fall_batch.py are new files.
# Then check it with `git apply --check` on a scratch copy of the current bin_bridge_asset.py. Usage: python c1_patch.py <tools dir> <new dir> <out patch> <scratch dir> <git exe>
import sys, os, difflib, subprocess, shutil
sys.dont_write_bytecode = True
TOOLS, NEW, OUT, SCR, GIT = sys.argv[1:6]; REL = 'Starship-Unreal-Lab/Tools/RockStation613/'
old = open(os.path.join(TOOLS, 'bin_bridge_asset.py'), encoding='utf-8', newline='').read()
assert '\r\n' not in old
edits = [("if split:assert atlas and split in ('drum','fixed','fixed-fit')\n",
          "batch=os.environ.get('WF711_BATCH')\nif split:assert atlas and (split in ('drum','fixed','fixed-fit') or (split=='batch' and batch))\n"),
         ("    if split:out=out/'split'/split\n", "    if split:out=Path(batch) if split=='batch' else out/'split'/split\n"),
         ("    expected_faces={'drum':144,'fixed':1928,'fixed-fit':1928}.get(split,2084 if shield else 2072)\n",
          "    expected_faces=spec['faces'] if split=='batch' else {'drum':144,'fixed':1928,'fixed-fit':1928}.get(split,2084 if shield else 2072)\n")]
new = old
for a, b in edits:
    assert new.count(a) == 1, a; new = new.replace(a, b)
parts = [''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'a/' + REL + 'bin_bridge_asset.py', 'b/' + REL + 'bin_bridge_asset.py'))]
for name in ('bin_bridge_batch.py', 'feeder711_fall_batch.py'):
    text = open(os.path.join(NEW, name), encoding='utf-8').read(); assert not os.path.exists(os.path.join(TOOLS, name)), name
    lines = text.splitlines(True)
    parts.append('diff --git a/%s%s b/%s%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s%s\n@@ -0,0 +1,%d @@\n' % (REL, name, REL, name, REL, name, len(lines)) + ''.join('+' + l for l in lines))
patch = ''.join(parts); open(OUT, 'w', encoding='utf-8', newline='\n').write(patch)
# check on a scratch copy
shutil.rmtree(SCR, ignore_errors=True); d = os.path.join(SCR, *REL.split('/')); os.makedirs(d); shutil.copyfile(os.path.join(TOOLS, 'bin_bridge_asset.py'), os.path.join(d, 'bin_bridge_asset.py'))
r = subprocess.run([GIT, 'apply', '--check', '-v', OUT], cwd=SCR, capture_output=True, text=True); print(r.stdout, r.stderr)
r2 = subprocess.run([GIT, 'apply', OUT], cwd=SCR, capture_output=True, text=True); assert r2.returncode == 0, r2.stderr
assert open(os.path.join(d, 'bin_bridge_asset.py'), encoding='utf-8').read() == new
for name in ('bin_bridge_batch.py', 'feeder711_fall_batch.py'): assert open(os.path.join(d, name), encoding='utf-8').read() == open(os.path.join(NEW, name), encoding='utf-8').read()
import py_compile
for name in ('bin_bridge_asset.py', 'bin_bridge_batch.py', 'feeder711_fall_batch.py'): py_compile.compile(os.path.join(d, name), cfile=os.path.join(SCR, name + '.pyc'), doraise=True)
print('PATCH_OK', r.returncode, len(patch.splitlines()), 'lines')
