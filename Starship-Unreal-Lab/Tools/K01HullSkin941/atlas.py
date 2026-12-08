"""Paint shoulder-skin details in centimetres, packed as shade, exposed metal, and rubbed paint."""
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 2048


def paint(top, side_seam=None):
    nx = SIZE
    ny = SIZE // 2
    x, v = np.meshgrid(-1260 + (np.arange(nx, dtype="f") + .5) * 1130 / nx,
                       (np.arange(ny, dtype="f") + .5) * (525 if top else 440) / ny
                       + (220 if top else -60))
    rng = np.random.default_rng(941 + int(top))
    grain = rng.normal(0, .027, x.shape).astype("f")
    shade = grain + .025 * np.sin(x * .22 + np.sin(v * .12)) * np.sin(v * .19)
    metal = np.zeros_like(x)
    rub = np.zeros_like(x)

    def band(d, width):
        return np.clip(1.0 - abs(d) / width, 0., 1.)

    def span(t, a, b, end=3):
        return np.clip((t - a) / end, 0, 1) * np.clip((b - t) / end, 0, 1)

    def groove(d, active, width=1.6):
        shade[:] += active * (-.86 * band(d, width) + .28 * band(d - width, width * .68))

    def fastener(px, pv):
        r = np.hypot(x-px, v-pv)
        shade[:] += -.78 * band(r-1.8, .75) + .20 * band(r-2.65, .65)
        shade[:] -= .55 * band(v-pv-.24*(x-px), .62) * (r < 1.4)
        metal[:] = np.maximum(metal, .63 * np.clip((2-r)/.6, 0, 1))

    def outline(points):
        nearest = np.full_like(x, 1e4)
        for (a,b),(c,d) in zip(points, points[1:] + points[:1]):
            dx,dy=c-a,d-b
            t=np.clip(((x-a)*dx+(v-b)*dy)/(dx*dx+dy*dy),0,1)
            nearest=np.minimum(nearest,np.hypot(x-a-t*dx,v-b-t*dy))
        return nearest

    if top:
        for sx in (-1082, -965):
            centre = sx + .00049 * (v-405)**2 - .085*(v-405)
            groove(x-centre, span(v, 312, 656), 2.65)
            for y in (331, 403, 490, 580, 633):
                fastener(sx+.00049*(y-405)**2-.085*(y-405)+5.7, y)
        # Slender folded margin tracing the actual planform of the sage hatch.
        lip=outline([(-792,368),(-418,354),(-430,437),(-762,546)])
        shade[:] -= .48 * band(lip, 1.35)
        # The removable panel has a narrow return at each end of the opening.
        end=x+716.-.15*(v-390)
        groove(end,span(v,366,516,6),2.3)
        for y in (379,421,462,499):
            fastener(-716+.15*(y-390)+6.5,y)
        for px,pv in [(-780,379),(-596,368),(-432,369),(-442,430),(-595,477),(-757,530)]:
            fastener(px,pv)
        rub[:] = .35*np.exp(-((x+567)/14)**2-((v-473)/5)**2)
    else:
        if side_seam is None:
            groove(v-203.5, span(x, -936, -200, 12),2.5)
            for px in (-899,-804,-687,-568,-465,-344,-233):
                fastener(px, 210.4)
        else:
            side_seam(x, v, groove, span, fastener)
        # MAIN836's rim and inset, also used by the MAIN846 moved access plate.
        # Centre the metal on the actual roll, between mouth and throat.
        mouth=np.array([(-899,12),(-463,12),(-435,29),(-435,147),(-453,173),
                        (-476,176),(-827,196),(-836,196),(-912,122),(-912,25)],float)
        center=mouth.mean(0)
        rolled=center+(mouth-center)*(1-np.array([4.4,3.8])/np.ptp(mouth,axis=0))
        rim=outline(rolled.tolist())
        metal[:] = np.maximum(metal, .93*band(rim, 2.8))
        shade[:] += .23 * band(rim, 2.2)
        # Small lid already has physical countersinks, gasket and a finger return.
        # Rub just below the captive lever and along a short part of the lower hem.
        touch=np.exp(-((x+385.7)/5.8)**2-((v-97)/14.)**2)
        bottom=band(v-37.5,2.0)*span(x,-379,-343)
        rub[:]=np.maximum(touch*.97,bottom*.84)
        wobble=np.sin(x*2.7+np.sin(v*1.42))+np.cos(v*3.1)
        metal[:] = np.maximum(metal, rub * np.clip(wobble+.35,0,1)*.88)
    encoded=np.stack((.5+.5*shade,metal,rub),axis=-1)
    return np.uint8(np.clip(encoded,0,1)*255+.5)


def make(out):
    result=out/"T_K01_ShoulderSkin_Masks.png"
    Image.fromarray(np.concatenate((paint(False),paint(True)),axis=0)).save(result)
    return result
