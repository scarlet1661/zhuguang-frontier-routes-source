"""Examine the top of the cast frame along a series of parallel sections."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from survey import prior
BASE='K01EngineReturn873'
def probe():
    faces=[];tags=[]
    for k in ('part_02484','part_02488','part_02479'):
        m,r,uv=prior.load(BASE,k)
        f=np.array(m.faces)
        faces.extend(f)
        tags.extend(np.array(list(r['slotAssets']))[m.slots])
    tree=prior.tree(np.array(faces))
    abbrev={'K01_Ivory':'I','K01_SageFrame':'F','K01_PanelPaint':'W','K01_Sage':'G','K01_Plenum':'P','mat_0237':'s','mat_0239':'u'}
    for x in [-1040,-1010,-990,-960,-920,-900,-870,-840,-812,-800,-790,-770,-750,-730,-710,-690,-670]:
        row=[]
        for v in range(240,501,10):
            p,n,i,_=tree.ray_cast((x,690+v/2,690-v/2),(0,-1,-1))
            row.append(f'{abs(p.y)+p.z:.0f}{abbrev.get(tags[i],"?")}' if p else '-')
        print(x,' '.join(row))
if __name__=='__main__':probe()
