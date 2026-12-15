"""Millimetre-fit carrier, modelled in UE local centimetres.

Two fixed open channels carry a travelling inner rail on four existing
carriages. With the drawer home no longitudinal member enters the boarding
well. During transfer X moves first. The paired landing runners then reach
in Y. Both visuals and clearance checks use the actual, compensated pose.
"""
import numpy as np
from boarding_press import upright

def stations(loops,outline):
    from live954 import ear_clip
    triangles=[]
    for a,b in zip(loops,loops[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a)
            triangles.extend([[a[i],a[j],b[j]],[a[i],b[j],b[i]]])
    for a in (loops[0],loops[-1]):
        for tri in ear_clip(outline):triangles.append(a[list(tri)])
    arr,parts,zero,duplicates=upright(np.array(triangles).round(6))
    assert (parts,zero,duplicates)==(1,0,0)
    return arr

def lengthwise(low,high,pts,cap=.26,bevel=.962):
    yz=np.asarray(pts,float)
    ctr=(yz.max(0)+yz.min(0))/2
    rings=[]
    for x,f in [(low,bevel),(low+cap,1.),(high-cap,1.),(high,bevel)]:
        rings.append(np.column_stack((np.full(len(yz),x),ctr+(yz-ctr)*f)))
    return stations(rings,yz)

def pair(table):
    edge=np.asarray(table)
    return np.vstack((edge,edge[::-1]*[-1,1]))
def fixed():
    # YZ channel with radiused arrises and a throat below. The front tongue
    # always has 34 cm of bearing left at full travel.
    profile=pair([(5.94,-16),(6.7,-16.21),(7.24,-16.8),(7.48,-17.54),
        (7.48,-29.35),(7.32,-30.09),(6.95,-30.64),(6.27,-31.),
        (3.58,-31.),(3.32,-30.72),(3.32,-29.38),(3.57,-29.06),
        (5.42,-29.06),(5.8,-28.65),(5.8,-18.55),(5.24,-17.93)])
    # join bottom and top traces independently along the two ends
    # (pair creates the open socket as a single concave section).
    return lengthwise(-294.,21.,profile+[0.,23.],.2,.99)
def shoe(forward):
    # Two bearings on a saddle. The two load paths share exactly the
    # same width as the original track. The underside sits on the runner.
    outline=pair([(8.52,-39.),(9.43,-38.09),(9.43,-33.56),(9.08,-32.75),
                  (8.31,-32.11),(7.61,-32.11),(6.93,-31.34),(3.36,-31.34)])
    bodies=[lengthwise(-11.68,11.68,outline+[0.,34.],.7,.903)]
    if forward:
        bodies.append(lengthwise(-278.,12.,pair([(4.62,-22.93),(5.37,-23.74),
               (5.37,-28.10),(4.84,-28.84)])+[0,34.],.48,.92))
        bodies.append(lengthwise(-9.4,9.4,pair([(2.7,-28.84),(2.86,-29.1),
               (2.86,-31.25),(2.95,-31.34)])+[0.,34.],.25,.962))
    else:
        # The rear bearing shoes engage the bottom flanges.
        for side in (-1.,1.):
            bodies.append(lengthwise(-9.5,9.5,np.array([(3.84,-31.34),(4.17,-31.),
                (6.05,-31.),(6.27,-31.34)])*[side,1]+[0.,34.],.2,.96))
    return np.concatenate(bodies)
def kit():
    pieces={f'part_{a:05}':fixed() if a>600 else shoe(a in (584,590))for a in (584,587,590,593,682,685)}
    # The roof of the retracted lift's guide tubes is 29.05 cm below deck.
    # Raise the return on the fixed rail; maintain a constant bearing datum
    # either side of the rack. Keep the transverse frames at exactly -39.
    for a,t in pieces.items():
        origin=-23. if int(a[5:])>600 else -34.
        z=t[:,:,2]+origin
        t[:,:,2]=np.interp(z,(-39.,-31.,-22.93,-16.),(-39.,-28.35,-22.93,-16.))-origin
    return pieces
