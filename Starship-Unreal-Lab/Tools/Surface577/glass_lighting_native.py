"""One bounded NullRHI read of glass lighting flags absent from earlier evidence."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from diagnose import L, E, module, read, write, ref, sha

H = L / 'Automation/Work/Release382Assets'
O = E / 'glass-lighting-native-r2'
assert not O.exists(), 'Inspect existing output rather than repeat.'
g = module('glassLighting577guard', L / 'Tools/World279/native.py')
g.idle(H)
O.mkdir()
script = Path(__file__).with_name('read_glass_lighting.py')
write(O / 'inputs.json', dict(script=ref(script), readOnly=True,
      knownGap='Earlier reads covered graph values, not translucency lighting/reflections.',
      stopFile=str(O / 'STOP')))
original_processes = g.guard.processes

def processes():
    assert not (O / 'STOP').exists(), 'User requested stop'
    return original_processes()

g.guard.processes = processes
args = [str(g.base.ENGINE / 'Binaries/Win64/UnrealEditor-Cmd.exe'),
        str(H / 'HostProject.uproject'), '-run=pythonscript',
        '-script=' + str(script), *g.FLAGS]
env = dict(os.environ, WF577_LAB=str(L), WAYFARER_COMMANDLET='1',
           PYTHONDONTWRITEBYTECODE='1')
sys.path.insert(0, str(L / 'Tools/Workflow'))
from resource_budget import reserve
with reserve('texture', timeout=60):
    code = g.hidden(args, H, env, 'read', O)
assert code == 0 and (O / 'read.json').exists(), 'Native read failed; log preserved.'
r = read(O / 'read.json')
assert all(sha(L / p) == sha(H / p) == value for p, value in r['sourceHashes'].items())
write(O / 'protection.json', dict(productionUnchanged=True, assetsSaved=False,
      personalSaveAccessed=False, clientStarted=False))
print(r['properties'])
