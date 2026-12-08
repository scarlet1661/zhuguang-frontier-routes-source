"""Read the two omitted actual canopy instances; no repeat of the prior material batch."""
import os,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref,module
H=L/'Automation/Work/Release382Assets';O=E/'glass-roles-native'
assert not O.exists(),'Inspect the existing result; do not repeat.'
g=module('glass577guard',L/'Tools/World279/native.py');g.idle(H)
O.mkdir();write(O/'inputs.json',dict(script=ref(Path(__file__).with_name('read_glass_roles.py')),readOnly=True))
args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript',
      '-script='+str(Path(__file__).with_name('read_glass_roles.py')),*g.FLAGS]
env=dict(os.environ,WF577_LAB=str(L),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
sys.path.insert(0,str(L/'Tools/Workflow'))
from resource_budget import reserve
with reserve('texture',timeout=60):code=g.hidden(args,H,env,'read',O)
assert code==0 and (O/'read.json').exists(),'Read failed; log retained.'
r=read(O/'read.json');assert all(sha(L/p)==sha(H/p)==h for p,h in r['sourceHashes'].items())
write(O/'protection.json',dict(productionUnchanged=True,noCopiesCreated=True,assetsSaved=False,personalSaveAccessed=False))
print([(x['instance'],x['parent'],x['scalars']) for x in r['materials']])
