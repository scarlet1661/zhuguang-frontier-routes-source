"""Redraw only the straight seams above the louvre and its adjacent service cover."""
import numpy as np
from PIL import Image
from K01HullSkin941.atlas import SIZE
from K01HullSkin942.paint import make_half
from K01HullSkin943.paint import MASK, formed_edge

# The two top edges meet at station -476. Offset both by the same normal
# distance; their intersection makes a continuous return at the shallow bend.
offset = 19.
long_grade = -20. / 351.
short_grade = -3. / 23.
long_z = 176. + offset * np.hypot(1., long_grade)
short_z = 176. + offset * np.hypot(1., short_grade)
vent_start, vent_end = -831., -451.
lid_start, lid_end = -397., -278.
fade = 4.


def vent_height(x):
    return np.minimum(long_z + long_grade * (x+476.), short_z + short_grade * (x+476.))


def vent_seam(x, v, groove, span, fastener):
    groove(v-vent_height(x), span(x, vent_start, vent_end, fade), 2.5)
    for station in (-804., -687., -568., -465.):
        fastener(station, vent_height(station)+6.9)


def seams(x, v, groove, span, fastener):
    vent_seam(x, v, groove, span, fastener)
    groove(v-203.5, span(x, lid_start, lid_end, fade), 2.5)
    fastener(-344., 210.4)


def shader(with_lid=True):
    vent_z = (f"min({long_z:.8f}+({long_grade:.8f})*(Q.x+476.),"
              f"{short_z:.8f}+({short_grade:.8f})*(Q.x+476.))")
    def reach(start, end):
        return (f"smoothstep({start:.1f},{start+fade:.1f},Q.x)"
                f"*(1.-smoothstep({end-fade:.1f},{end:.1f},Q.x))")
    vent_reach = reach(vent_start,vent_end)
    if not with_lid:
        return {"height":vent_z, "reach":vent_reach}
    return {"height":f"(Q.x < {lid_start:.1f} ? {vent_z} : 203.5)",
            "reach":f"({vent_reach}+{reach(lid_start,lid_end)})"}


def paint(prior, dest, *, stamps=seams, zone_bottom=182):
    rgba = np.array(Image.open(prior/(MASK+".png")).convert("RGB"))
    side = rgba[:SIZE//2]
    new_base, _ = make_half(False, stamps)
    xs = -1260. + (np.arange(SIZE, dtype='f')+.5)*1130/SIZE
    zs = -60. + (np.arange(SIZE//2, dtype='f')+.5)*440/(SIZE//2)
    x,z = np.meshgrid(xs,zs)
    gate,_,shade,metal,rub = formed_edge(x,z)
    target = 255*np.clip(np.stack((shade,metal,rub),axis=2),0,1)
    updated = new_base + (target-new_base)*gate[:,:,None]
    # Only the small area around the old/new stamps can have changed.
    zone = (x>=-939)&(x<=-197)&(z>=zone_bottom)&(z<=229)
    stamped = np.uint8(np.clip(updated,0,255)+.5)
    assert np.array_equal(stamped[~zone],side[~zone])
    side[zone] = stamped[zone]
    Image.fromarray(rgba).save(dest/(MASK+".png"))
