"""Map the highlight in the original Shipping shot onto the 873 assembly."""
from pathlib import Path
import sys
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01EngineReturn873.return_scene import assembly, site, prior

if __name__ == '__main__':
    parts, piv = assembly()
    bvh, labels = site.make_tree(parts, piv)
    cam = site.measure.Camera('stern')
    for y in (579, 589, 598, 605, 611, 619, 627, 636):
        for x in (958, 968, 978, 987, 994, 1001, 1007):
            p,n,i,_ = bvh.ray_cast(cam.eye, cam.ray(x+.5,y+.5))
            if p:
                print(x,y,labels[i][:2], 'X,V,H', *(round(v,1) for v in (p.x,abs(p.y)-p.z,abs(p.y)+p.z)), flush=True)
