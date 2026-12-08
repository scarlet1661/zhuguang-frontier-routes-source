import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey_zone import *
p,v=scene()
p.pop(KEY)
tr,lab=site.make_tree(p,v)
for x in (677,692,714,744,780,810,850,880,896,906,913,918,923,930,945,960,982,1002,1022,1042,1060):
    print(x,[(z,round(h.y,1) if h and h.y>10 else None) for z in [-34,-24,-16,-5,12,30,48,62,78,91,120,160,185] if (h:=tr.ray_cast((x,800,z),(0,-1,0))[0])])

