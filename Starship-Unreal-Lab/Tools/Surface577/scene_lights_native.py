"""One guarded read of the same map bytes used by the ordinary client."""
import os,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref,module
H=Path(os.environ['LOCALAPPDATA'])/'Temp/WayfarerPackaging/20261031-182805-0c5b8b53'
O=E/'scene-lights-native';assert not O.exists()
g=module('lights577guard',L/'Tools/World279/native.py');g.idle(H)
rel='Content/Wayfarer/Maps/WayfarerPlay.umap';before=sha(L/rel);assert sha(H/rel)==before
O.mkdir();script=Path(__file__).with_name('read_scene_lights.py')
write(O/'inputs.json',dict(map=rel,mapSHA=before,script=ref(script),host=str(H)))
args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'WayfarerCandidate.uproject'),
      '-run=pythonscript','-script='+str(script),*g.FLAGS]
env=dict(os.environ,WF577_LAB=str(L),WF577_LIGHT_HOST=str(H),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
sys.path.insert(0,str(L/'Tools/Workflow'));from resource_budget import reserve
try:
    with reserve('texture',timeout=60):code=g.hidden(args,H,env,'read',O)
    assert code==0 and (O/'read.json').exists(),'Read failed; inspect log before retry.'
finally:
    write(O/'protection.json',dict(productionMapUnchanged=sha(L/rel)==before,hostMapUnchanged=sha(H/rel)==before,
        assetsCopied=False,personalSaveAccessed=False,assetsSaved=False))
print(read(O/'read.json')['lights'])
