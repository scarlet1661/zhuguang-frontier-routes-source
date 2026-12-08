"""Photograph the read-back keel alone and between its adjacent static skins."""
import sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Keel927 import site
from K01HullJoints866 import clay
def render(output=site.OUT):
    out=output/'review';out.mkdir(parents=True,exist_ok=True)
    model=output/'model'
    row=site.read(model/'manifest.json')['parts'][site.KEY]
    key=site.KEY
    raw=site.src.batch_models(model/row['fbx'],{key})[key]
    around,_trees,_row=site.sources()
    around={n:v for n,v in around.items() if n in ('part_02484','part_02460','SM_K01_ForwardShell829')}
    around[key]=(raw,np.array(row['pivotCm']))
    parts={};piv={}
    # Roll the entire assembly and its normals together under the studio softboxes.
    for n,(mesh,p) in around.items():
        parts[n]={**mesh,'V':mesh['V']*[1,-1,-1],'N':mesh['N']*[1,-1,-1]}
        piv[n]=p*[1,-1,-1]
    clay.main(({key:parts[key]},{key:piv[key]}),out,solid=True,views=[
            ('isolated',(-.73,0,.61),(.32,-1,1.58),22.3)])
    clay.main((parts,piv),out,solid=True,views=[
            ('aft-junction',(-9.65,0,.52),(-.65,-.45,1.2),7.4),
            ('nose-junction',(7.4,0,.63),(.46,-.48,1.3),8.4)])


if __name__=='__main__':render()
