"""Apply only the port/starboard front joint repair to the frozen three-change R15."""
import bpy
import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from r16_console_joint import apply

ev = here.parents[2]/'Automation/Evidence/K01HelmIntegration'
prior = json.loads((ev/'craft-r15/assembly.json').read_bytes())
base = Path(bpy.data.filepath)
def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
if base.resolve()!=Path(prior['source']).resolve() or digest(base)!=prior['sha256'] or len(prior['changes'])!=3:
    raise ValueError('Open complete frozen R15 before trimming the seat')
modules = {r['object']:r['module'] for r in json.loads((ev/'native-r15/source-map.json').read_bytes())['objects']}
edits = [dict(module=modules[n],object=n,action='edit') for n in apply()]
target = ev/'fit/K01-flightdeck-craft-r16.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
dst = ev/'craft-r16'; dst.mkdir(exist_ok=True)
receipt = dict(source=str(target),sha256=digest(target),baseSource=str(base),baseSourceSHA256=prior['sha256'],changes=edits)
(dst/'assembly.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
print(receipt)
