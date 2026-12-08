"""Verify deliberate formed contact on the two original pedal heel slides in ship centimetres."""
import numpy as np
from mathutils import Vector

from door_glass_clearance import bounds, tree


SLIDES = {f'K01 pedals | longitudinal pressed heel slide {s}' for s in ('-1','1')}


def check_slide(before, after, shoe):
    lo, hi = bounds(before)
    new_lo, new_hi = bounds(after)
    if np.any(new_lo[:2] < lo[:2]-.002) or np.any(new_hi[:2] > hi[:2]+.002):
        raise ValueError('The formed heel slide projects outside the previously fitted sheet footprint')
    trees = (tree(before), tree(after))
    down = Vector((0,0,-1))
    minimum, maximum, count = 1e5,-1e5,0
    for x in np.arange(np.floor(lo[0])+.125, hi[0], .25):
        for y in np.arange(np.floor(lo[1])+.125, hi[1], .25):
            eye = Vector((float(x), float(y), float(shoe[1,2]+2)))
            hits = [t.ray_cast(eye, down)[0] for t in trees]
            if any(h is None for h in hits):
                if not all(h is None for h in hits):
                    raise ValueError('Heel slide lost part of its original supporting surface')
                continue
            displacement = float(hits[1].z-hits[0].z)
            minimum, maximum = min(minimum,displacement), max(maximum,displacement)
            count += 1
    if not count or maximum > 1.0 or minimum < -.05 or new_hi[2] >= shoe[1,2]:
        raise ValueError(f'Heel contact surface exceeds the specified pressed profile: {minimum}, {maximum}')
    return dict(samples=count, samplePitchCm=.25, faceRiseRangeCm=[minimum,maximum],
                verticalClearAbovePressedSheetCm=float(shoe[1,2]-new_hi[2]),
                measuredXYFootprint=[new_lo[:2].tolist(),new_hi[:2].tolist()])
