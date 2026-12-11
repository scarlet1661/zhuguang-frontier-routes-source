"""Compare the static, unloaded seat. Raw BVH contacts are retained for joint review."""
import sys,json
from accept1038 import read,root,sha,take
from PIL import Image
import numpy as np

z=sys.argv[1]
assert z.endswith("48B3R50A")
folder=root/z
source=z[:-3]
old=read(root/source/'changes.json')
new=read(folder/'changes.json')
assert new['previousSHA256']==old['modelSHA256']==read(root/source/'acceptance1048.json')['model']
assert sha(folder/new['model'])==new['modelSHA256']
a,views,exe,frames=take('chair50',source)
b,matched,exe2,after=take('chair50',z)
assert views==matched and len(frames)==len(after)==7 and exe==exe2==sha(root/'client1049/WayfarerCandidate-Win64-Shipping.exe')
c=read(folder/'cooked.json')
assert all(sha(folder/'pack'/k)==v for k,v in c['files'].items())
assert sha(folder/'K01-helm.glb')==c['glb']
mounted=set(read(b/'mounted.json')['after'].values())
assert set(c['files'].values())<=mounted
before={r['object']:r for r in old['changes']}
current={r['object']:r for r in new['changes']}
assert len(current.keys()-before.keys())==15 and len(before.keys()-current.keys())==5
assert all(before[k]==current[k] for k in before.keys() & current.keys())
changes={}
for name in frames:
    p,q=[np.array(Image.open(d/(name+'.png')).convert('RGB'),dtype=np.int16) for d in [a,b]]
    y,x=np.where(np.max(np.abs(p-q),axis=2)>26)
    changes[name]=len(y)
    print(name,len(y),np.percentile(x,[2,98]).astype(int),np.percentile(y,[2,98]).astype(int))
fit=read(folder/'inter-zone.json')
assert fit['model']==new['modelSHA256']
report=dict(model=fit['model'],phase=[sha(d/'phase-108.json') for d in [a,b]],exe=exe,views=views,px26=changes,
    rawContactPairs=len(fit['contacts']),status='static visual inspection only',installed=False,seatMotionVerified=False)
(folder/'inspection1050.json').write_text(json.dumps(report,indent=1),encoding='utf8')
