"""Roll the exposed edge back into the belly and run its narrow crown out before both tips."""
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Keel927 import model as original
from K01Keel927 import joins, site

OUT = site.OUT.parent / HERE.name
PREVIOUS = site.OUT / 'model'
CUTS = np.array([.5, .54, .58, .605, .63, .665, .71, .79, .85, .91, .944, .962, 1.])
RATIOS = np.r_[-CUTS[::-1], 0., CUTS]

def ease(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3.-2.*t)

def contour(meshes, trees):
    stations, previous, face = original.contour(meshes, trees)
    rows, roofs = [], []
    for x, closed, row in zip(stations, previous, face):
        width = row[-1, 1]
        land = row[len(row)//2, 2]
        old_roof = closed[len(row):][::-1]
        end_weight = ease((x-stations[0])/157)*ease((stations[-1]-x)/170)
        # The crown has an almost constant physical width. Its metal disappears into both scarf ends.
        crown_half = (0.38+4.2*end_weight)/width
        actual = np.interp(abs(RATIOS), [0,.5,.58,.605,.63,.85,.962,1.],
                           [0,.5,.605-crown_half,.605,.605+crown_half,.85,.962,1.])
        ys = np.sign(RATIOS)*actual*width
        rim = np.where(ys<0, row[0,2], row[-1,2])-6.8
        # One eased pressing at the land, followed by a broader face that feathers into the skin.
        curve = .69*ease((actual-.5)/.42) + .31*ease((actual-.555)/.14)
        z = land + (rim-land)*curve
        outer = actual>=.91
        for j in np.flatnonzero(outer):
            z[j] = np.interp(actual[j], [.91,.944,.962,1.],
                             [land + (rim[j]-land)*(.69*ease(.41/.42)+.31),
                              rim[j]-.30, rim[j]-.14, rim[j]+6.8])
        # At the side root the reveal stays embedded even where the backing changes slope.
        rows.append(np.column_stack((np.full_like(ys,x),ys,z)))
        top = np.interp(ys,old_roof[:,1],old_roof[:,2])
        roofs.append(np.column_stack((np.full_like(ys,x),ys,top))[::-1])
    face = np.asarray(rows)
    return stations, np.concatenate((face,np.asarray(roofs)),axis=1), face

def material(mid):
    if .58 <= mid < .63:
        return 2
    return 1 if mid < .91 else 0

def main():
    import hashlib
    row=site.read(PREVIOUS/'manifest.json')['parts'][site.KEY]
    assert hashlib.sha256((PREVIOUS/row['fbx']).read_bytes()).hexdigest()==row['sha256']
    original.build(contour, RATIOS, material, OUT/'model', normal_limit=.93)
    joins.run(OUT)

if __name__=='__main__':
    main()
