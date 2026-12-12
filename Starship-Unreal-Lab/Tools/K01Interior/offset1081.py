"""Cross-check 12 real outside leaf pieces in the original and inset UE readbacks."""
import sys, json, hashlib
import numpy as np
from pathlib import Path
from surface1030 import transforms
def compare(original,update):
    def load(f):
        b=f.read_bytes()
        return ({i['queryId']:i for i in json.loads(b)['items'] if i.get('visible') and i.get('lod0Indices')},hashlib.sha256(b).hexdigest())
    ref,h0=load(original/'geometry.json')
    new,h1=load(update/'geometry.json')
    entries={}
    for idx in [*range(1095,1101),*range(1106,1112)]:
        key='part_%05d'%idx
        a,b=ref[key],new[key]
        changed=set(k for k in a if a[k]!=b[k])
        assert changed=={'shipRelativeTransform','shipBoundsCm'},(key,changed)
        dv=transforms(b)-transforms(a)
        err=np.abs(dv-[0.,-6.45,0.]).max()
        assert err<.001,(key,err)
        entries[key]=dict(vertices=len(dv),triangles=b['lod0NumTriangles'],deltaCm=np.mean(dv,0).tolist(),maxErrorCm=float(err))
    result=dict(before=h0,after=h1,stableLocalGeometryAndMaterials=True,parts=entries)
    (update/'outer-skin-audit.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    print('verified',len(entries),'leaves/trim; max vertex error in cm',max(x['maxErrorCm'] for x in entries.values()))
if __name__=='__main__':
    ev=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
    compare(*(ev/('probe79-M02R2-'+key+'-C02') for key in sys.argv[1:]))
