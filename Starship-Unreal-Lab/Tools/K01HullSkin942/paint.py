"""Paint the K-01 skin in ship centimetres. Keep the earlier pressed seams and paint swatches."""
import numpy as np
from PIL import Image
from K01HullSkin941.atlas import SIZE, paint

HATCH = [(-799,365),(-411,350),(-425,441),(-764,552)]
MOUTH = [(-899,12),(-463,12),(-435,29),(-435,147),(-453,173),(-476,176),
         (-827,196),(-836,196),(-912,122),(-912,25)]

def ease(values):
    t = np.clip(values, 0, 1)
    return t*t*(3-2*t)

def field(x, y, points):
    """Distance in cm, positive inside the outline."""
    distance = np.full_like(x, 1e4)
    inside = np.zeros(x.shape, bool)
    for (a,b),(c,d) in zip(points,points[1:]+points[:1]):
        dx,dy = c-a,d-b
        fraction = np.clip(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1)
        distance = np.minimum(distance, np.hypot(x-a-dx*fraction,y-b-dy*fraction))
        if dy:
            inside ^= ((b>y)!=(d>y)) & (x < a+dx*(y-b)/dy)
    return np.where(inside,distance,-distance)

def make_half(top, side_seam=None):
    shape = (SIZE//2,SIZE)
    dv = (525 if top else 440)/shape[0]
    dx = 1130/SIZE
    x,v = np.meshgrid(-1260+(np.arange(SIZE,dtype='f')+.5)*dx,
                      (220 if top else -60)+(np.arange(shape[0],dtype='f')+.5)*dv)
    base = paint(top, side_seam).astype('f')/255.
    shade,metal,polish = base.transpose(2,0,1)
    rng = np.random.default_rng(19819+top)
    def oval(cx,cy,rx,ry,tilt=0):
        return np.exp(-((x-cx)/rx)**2-((v-cy-(x-cx)*tilt)/ry)**2)
    if top:
        dist = field(x,v,HATCH)
        footprint = ease((dist-2)/9)
        latch = oval(-565,451,20,9,-.32)
        thumb = oval(-565,440,18,9,-.32)
        pads = [(-748,454,29,40,.14),(-666,431,33,44,-.18),(-578,419,30,32,.12),(-473,393,35,23,-.12)]
        wear_edge = np.zeros_like(x)
        rim = np.zeros_like(x)
    else:
        rim_dist = field(x,v,MOUTH)
        # The rolled lip turns into the aperture on its inside edge.
        rim = ease((rim_dist+5.2)/2.6)*ease((5.6-rim_dist)/2.8)
        lid = field(x,v,[(-397,36),(-390,32),(-285,32),(-278,39),(-278,158),(-286,167),(-390,167),(-397,159)])
        dist = lid
        footprint = ease((lid-1.4)/7)
        latch = oval(-385,98,5.8,20,.15)
        thumb = oval(-377,92,9,18,-.25)
        pads = [(-366,119,23,20,.18),(-322,81,19,29,-.2)]
        wear_edge = ease((2.7-abs(lid-2.5))/2.0)*oval(-371,36,21,7)
    press = np.zeros_like(x)
    for cx,cy,rx,ry,t in pads:
        press += oval(cx,cy,rx,ry,t)
    # The sheet follows its rolled stock direction. Across the shoulder the
    # shallow crowns taper with the lid and fade before the folded hem.
    if top:
        width=np.clip(186-(x+764)*.31,65,190)
        across=(v-(363-(x+764)*.035))/width
        sweep=across+.028*np.sin((x+700)/93)
        formed=np.exp(-((sweep-.34)/.14)**2)+.75*np.exp(-((sweep-.71)/.15)**2)
        crown=footprint*(1.65*formed+.58*press)
        rolling=np.sin(sweep*48.+.52*np.sin(x/42.))
        coat=footprint*(.14*(formed-.53)+.036*rolling+.014*np.sin(v*1.2+x*.047))
    else:
        crown=footprint*(.41*press)+.65*rim
        coat=footprint*(.028*(press-.45)+.015*np.sin(x*.075+v*.22))
    paint_grain = rng.normal(0,.032,shape).astype('f')
    shade += coat + footprint*paint_grain
    # Pressure polish at the thumb pad, then small individual paint losses
    # at the latch travel end. The wear softens out into intact paint.
    scratches = np.sin(v*1.61+x*.56+.88*np.sin(x*.4))+np.cos(v*.48-x*.39)
    scuffs = np.maximum(0, .66*thumb+.96*latch-.34+.17*scratches)
    # Narrow feathered arcs swept by the hand at the moving end of the pull.
    if not top:
        arc=np.abs(np.hypot(x+388,v-99)-12.5)
        scuffs+=.51*np.exp(-(arc/1.55)**2)*oval(-378,94,8.8,13.5)
    polish[:] = np.maximum(polish,np.clip(.98*thumb+.70*latch+.76*wear_edge,0,1))
    metal[:] = np.maximum(metal,np.clip(.91*rim+.89*scuffs+.50*wear_edge,0,1))
    shade += .12*rim + .06*scuffs
    slope_v,slope_x = np.gradient(crown,dv,dx)
    # Packed local derivatives, independent of the mesh's atlas tangent.
    grad = np.stack((.5-.5*slope_x,.5-.5*slope_v,np.full_like(x,.5)),axis=-1)
    return [np.uint8(np.clip(arr,0,1)*255+.5) for arr in (base,grad)]

def make(folder):
    side, top = make_half(False),make_half(True)
    for i,file in enumerate(("T_K01_ShoulderSkin_Masks","T_K01_PressedSkin_Slope")):
        Image.fromarray(np.concatenate((side[i],top[i]))).save(folder/(file+".png"))
