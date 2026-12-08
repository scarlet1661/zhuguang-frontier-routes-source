"""Thicken the two upper carrier cheeks between the retained hinge seats."""
from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForePlate909 import plate
from K01ForeFootYoke903 import check


OUT = plate.OUT.parent / HERE.name
KEY = 'SM_K01_Box_Carrier'
STATIONS = (6., 12., 17., 30., 38., 43., 49.)
ADDED_HALF_WIDTH = (0., 1.02, 1.5, 1.5, 1.5, 1.02, 0.)


def clip(poly, axis, x, sign):
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = sign*(a[axis]-x), sign*(b[axis]-x)
        if da >= 0:
            result.append(a)
        if da*db < 0:
            result.append(a+(b-a)*(da/(da-db)))
    return result


def thicken(faces, materials):
    result, slots = [], []
    for tri, slot in zip(faces, materials):
        if slot == 1:
            result.append(tri)
            slots.append(slot)
            continue
        polygons = [list(tri)]
        for axis,x in [*((0,x) for x in STATIONS),(2,-5.),(2,-1.)]:
            split = []
            for poly in polygons:
                xs = [pt[axis] for pt in poly]
                if min(xs) < x < max(xs):
                    split.extend([clip(poly,axis,x,1),clip(poly,axis,x,-1)])
                else:
                    split.append(poly)
            polygons = split
        for poly in polygons:
            pts = np.array(poly)
            mid = 170.55 if pts[:,1].mean() < 192. else 215.
            extra = np.interp(pts[:,0], STATIONS, ADDED_HALF_WIDTH)*np.clip((pts[:,2]+5.)/4.,0.,1.)
            fraction = (pts[:,1]-mid)/(3.35/2)
            if mid < 192.:
                pts[:,1] += extra*(1.70/3.)*(fraction-1.)
            else:
                outer = .2/1.5
                pts[:,1] += extra*np.where(fraction>0, fraction*outer, fraction)
            for j in range(1,len(pts)-1):
                facet = pts[[0,j,j+1]]
                if np.linalg.norm(np.cross(facet[1]-facet[0],facet[2]-facet[0])) > 1.e-7:
                    result.append(facet)
                    slots.append(slot)
    return np.array(result), np.array(slots)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    full = np.load(plate.prior.OUT/'author.npz')
    parts = {k:(full[k], full[k+'_slots']) for k in full.files if not k.endswith('_slots')}
    shoe = np.load(OUT.parent/'K01AnkleSeat910/plate.npz')
    parts['Shoe'] = shoe['Shoe'], shoe['Shoe_slots']
    before, slots = parts['Carrier']
    tris, slots = thicken(before, slots)
    parts['Carrier'] = tris, slots
    check.main(lambda:parts, plate.motion, OUT)
    np.savez_compressed(OUT/'carrier.npz',Carrier=tris,Carrier_slots=slots)

if __name__ == '__main__':
    main()

