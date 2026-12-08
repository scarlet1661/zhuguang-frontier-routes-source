"""Show the actual opposite fitting with a reflected camera transform."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'model'))
from scene886 import scene,site,KEY,OUT
from K01HullJoints866 import clay
parts,piv=scene()
for label in ('before','after'):
    if label=='after':parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    front={k:r for k,r in parts.items() if np.max(r['V'][:,0]*100+piv[k][0])>640}
    clay.main((front,piv),OUT/'review',solid=True,views=[('other-'+label,(8.87,2.19,1.05),(.56,1.,.28),6.75)])
