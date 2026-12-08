"""Probe the visible plate-to-shell strip on both cheeks of the assembled FBX."""
from pathlib import Path
import json
import sys
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / 'model'))
from sections import KEY, meshes, site

def scan(parts, pivots):
    tree, labels = site.make_tree(parts, pivots)
    results = {}
    for side in [-1, 1]:
        rows = []
        for x in np.arange(935., 1046., 1.):
            seam_z = np.interp(x, [924,938,976,1010,1040,1068], [77,74,62,51,40,32])
            for dz in np.arange(-4.,4.5,.5):
                point,normal,i,_ = tree.ray_cast((x,side*680,seam_z+dz),(0,-side,0),560)
                # make_tree reflects FBX Y into ship space without reversing face indices.
                outward_y = -normal.y if point else 0.
                rows.append((bool(point), bool(point) and labels[i][0]==KEY,
                             bool(point) and outward_y*side < 0))
        results[str(side)] = dict(zip(['samplePoints','noSurfaceHit','hitForwardShell','backFaceFirst'],
                                     [len(rows),sum(not a for a,_,_ in rows),
                                      sum(b for _,b,_ in rows),sum(c for _,_,c in rows)]))
    return results

parts,pivots=meshes()
before=scan(parts,pivots)
parts[KEY]=site.fbx.batch_models(here/'model'/(KEY+'.fbx'),{KEY})[KEY]
after=scan(parts,pivots)
out=here.parents[1]/'Automation/Evidence'/here.name
(out/'export-joint-scan.json').write_text(json.dumps(dict(before=before,after=after),indent=2))
print(before,after)
assert all(q['noSurfaceHit']==0 and q['backFaceFirst']==0 for q in after.values())
