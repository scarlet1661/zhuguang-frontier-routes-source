"""Correct pre-launch resource staging only; retain the compiled isolated client."""
import sys
sys.dont_write_bytecode=True
import capture as c
old=c.read(c.OUT/c.INPUT_FILE);new=c.inputs();build=c.read(c.OUT/c.BUILD_DIR/'build.json')
assert build['hostRestored'] and build['testOnly'] and build['sha']==c.sha(c.OUT/c.BUILD_DIR/c.EXE.name)
assert not list((c.OUT/c.BUILD_DIR/'720').glob('*.png')) and not (c.OUT/c.BUILD_DIR/'720/status.json').exists()
assert set(new)-set(old)=={'bindingPakSHA256'}
assert {k for k in old if old[k]!=new[k]}=={'driverSha256'}
assert old['sourceSha256']==c.sha(c.PROBE)
c.write(c.OUT/'prelaunch-staging-correction.json',dict(reason='Ordinary binding is UFS-packed, not loose; no client launched. Stage a JSON-only patch, not a source rebuild.',
 oldInputs=old,newInputs=new,exeSHA256=build['sha']))
c.write(c.OUT/c.INPUT_FILE,new)
print('Only staging identity updated; executable and native/product inputs unchanged.')
