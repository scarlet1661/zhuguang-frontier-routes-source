"""Make one same-vertex winding correction to the complete frozen R16 source."""
from pathlib import Path
import hashlib,json,sys
import bpy

here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
from r17_brow_winding import apply
ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
prior=json.loads((ev/'craft-r16/assembly.json').read_bytes());base=Path(bpy.data.filepath)
if Path(prior['source']).resolve()!=base.resolve() or sha(base)!=prior['sha256']:raise ValueError('Open the frozen R16 source')
modules={o['object']:o['module'] for o in json.loads((ev/'native-r16/source-map.json').read_bytes())['objects']}
edits=[dict(module=modules[k],object=k,action='edit') for k in apply()]
target=ev/'fit/K01-flightdeck-craft-r17.blend';bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
out=ev/'craft-r17';out.mkdir(exist_ok=True)
receipt=dict(source=str(target),sha256=sha(target),baseSource=str(base),baseSourceSHA256=prior['sha256'],changes=edits)
(out/'assembly.json').write_text(json.dumps(receipt,indent=2),encoding='utf8');print(receipt)
