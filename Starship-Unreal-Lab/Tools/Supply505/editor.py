"""Compile exactly the accepted normal MAIN505 sources in the existing editor host."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(L / 'Tools'))
from Interstellar494 import editor as b
p = L / 'Tools/Interstellar494/editor.py'
t = p.read_text('utf8')
t = t.replace("E=L/'Automation/Evidence/Interstellar494'", "E=L/'Automation/Evidence/Supply505'").replace('==494', '==505').replace('MAIN494', 'MAIN505')
t = t.replace('Automation/Evidence/Interstellar492/editor/build-status.json', 'Automation/Evidence/Review504/editor/build-status.json').replace("backup=OUT/'prior-492'", "backup=OUT/'prior-504'")
a = "integrated=read(E/'source-integration.json')['files']+read(E/'audit-integration.json')['files']\n    assert changed=={x['path'].removeprefix('Plugins/WayfarerRuntime/Source/') for x in integrated if x['path'].startswith('Plugins/WayfarerRuntime/Source/')}"
assert t.count(a) == 1
t = t.replace(a, "assert changed==set(read(E/'normal/cpu.json')['reviewedSourceDelta'])")
exec(compile(t, str(p), 'exec'), b.__dict__)
if __name__ == '__main__':
    b.build()
