"""Copy the verified native baseline then seed the one measured shader override."""
import json
from pathlib import Path
import shutil
import sys
from specular_transfer import GLARE_SKIN

previous,current=(Path(d).resolve() for d in sys.argv[1:3])
if previous==current:raise ValueError('An incremental finish requires a separate output')
current.mkdir(exist_ok=True,parents=True)
for name in ('host/Content','host/Saved/Cooked','textures'):
    shutil.copytree(previous/name,current/name,dirs_exist_ok=True)
for f in [*previous.glob('*.json'),previous/'K01-helm.glb']:
    if f.name not in ('cooked.json','glare-transfer.json'):shutil.copy2(f,current/f.name)
plan_path=current/'material-plan.json';plan=json.loads(plan_path.read_bytes())
measured=next(r for r in json.loads((current/'targeted-material-spots.json').read_bytes()) if r['material']==GLARE_SKIN)
record=next(v for v in plan.values() if v['source']==GLARE_SKIN)
record['ior']=measured['BRDF']['IOR']['default']
plan_path.write_text(json.dumps(plan,ensure_ascii=False,indent=1),encoding='utf8')
