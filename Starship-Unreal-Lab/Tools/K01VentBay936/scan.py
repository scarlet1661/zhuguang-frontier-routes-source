from pathlib import Path
import sys, json
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Transom920.model.inspect import base
from K01ServiceLadder930 import geometry as g
prev=here.parents[1]/'Automation/Evidence/K01RoofService935/model'
out=prev.parents[1]/'K01VentBay936/model'
hull,hrow,uv=base(prev)
p=np.asarray(hull.faces)[:,:,:3]
X=p[:,:,0];Y=p[:,:,1];Z=p[:,:,2]
# Full span & endcap vertices of the installed grille, tested on the cumulative hull.
cut=(np.logical_or(np.isclose(X,-159,atol=.02),np.isclose(X,-397,atol=.02)).all(axis=1)&(Y.min(1)>-224)&(Y.max(1)<-195)&(Z.min(1)>290))
if __name__=='__main__':
 print('SLAT',cut.sum(),np.unique(p[cut].reshape(-1,3).round(2),axis=0).tolist(),flush=True)
 r=json.loads((prev/'manifest.json').read_bytes())['parts']['SM_K01_Roof935Station']
 m=g.io.read_surface(g.io.source.batch_models(prev/r['fbx'],{r['part']})[r['part']],100,np.zeros(3))
 geo=np.array(m.faces)[:,:,:3]
 mask=(geo[:,:,0].min(1)>=-131)&(geo[:,:,0].max(1)<-39)&(geo[:,:,1].min(1)>-235)&(geo[:,:,1].max(1)<-194)&(geo[:,:,2].min(1)>290)
 print('OLD',mask.sum(),geo[mask].min((0,1)),geo[mask].max((0,1)),flush=True)
