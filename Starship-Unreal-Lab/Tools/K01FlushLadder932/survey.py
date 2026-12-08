from pathlib import Path
import sys, numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofLadder931.section import load,hits
trees=load()
for z in [92,106,198,222,275,289,300,305,309]:
    for x in [325,365,404,450,489]:
        hit=hits(trees,(x,-600,z),(0,1,0))[:3]
        print(x,z,[(k,float(p[1])) for _,k,p in hit])

