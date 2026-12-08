from pathlib import Path
import json
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS/'K01NoseCheek883/model'))
from survey_zone import prior,KEY,site
OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
CASES={KEY:'K01SillReturn886','part_02488':'K01CowlBlend874','part_02487':'K01CowlBlend874'}
def islands(key):
    mesh,row,uv=prior.load(CASES[key],key)
    f,s=np.asarray(mesh.faces),np.asarray(mesh.slots)
    labels=prior.islands(f[:,:,:3])
    return mesh,row,uv,f,s,labels
