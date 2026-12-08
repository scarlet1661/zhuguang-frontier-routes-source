"""Closed hardware and a folded front edge for the K-01 galley. Dimensions in ship cm."""
import math
import numpy as np
from forms import STEEL, RUBBER, MIRROR, material, joined, rod, ring_rect, mesh_object
from GalleySinkA.model import turned_ring

PAINT="mat_0001"
COUNTER="mat_0020"


def face_plate(name,x,z,hx,hz,y0,y1,r,finish):
    rings=[]
    for y,cut in ((y0,.15),(y0+.10,0),(y1-.10,0),(y1,.13)):
        rings.append([(a,y,b) for a,b in ring_rect(x,z,hx-cut,hz-cut,r-cut,4)])
    return mesh_object(name,rings,material(finish))


def screw(x,y,z):
    # Two coined lips form an actual recessed driver slot across the head.
    radius=.71
    bits=[rod("Head seat",[(x,y,z),(x,y+.19,z)],radius,material(STEEL),12)]
    theta=math.radians(28);s=math.asin(.13/radius)
    for start in (0,math.pi):
        arc=[]
        for t in np.linspace(start+s,start+math.pi-s,10):
            u,v=radius*math.cos(t),radius*math.sin(t)
            arc.append((x+u*math.cos(theta)-v*math.sin(theta),z+u*math.sin(theta)+v*math.cos(theta)))
        bits.append(mesh_object("Split screw crown",[[(a,y+d,b) for a,b in arc] for d in (.18,.33)],material(STEEL)))
    return joined(bits,STEEL)


def hinge(cx,z):
    x=cx-31.0; y=-190.65
    center=np.array((x,y))
    parts=[rod("Captive hinge pin",[(x,y,z-5.45),(x,y,z+5.45)],.67,material(STEEL),12)]
    for lo,hi in ((-5.04,-2.06),(-1.80,1.80),(2.06,5.04)):
        parts.append(turned_ring("Rolled knuckle",center,[(1.21,z+lo),(1.39,z+lo+.21),
            (1.39,z+hi-.21),(1.21,z+hi),(.75,z+hi),(.75,z+lo)],STEEL,14))
    parts.append(turned_ring("Peened upper head",center,[(.72,z+5.05),(.99,z+5.17),(.99,z+5.42),
                        (.80,z+5.59),(.33,z+5.59),(.33,z+5.05)],STEEL,12))
    parts.append(turned_ring("Lower thrust washer",center,[(1.10,z-2.01),(1.10,z-1.86),
                             (.71,z-1.86),(.71,z-2.01)],RUBBER,12))
    parts.append(face_plate("Moving hinge leaf",x+2.78,z,2.91,2.92,-192.19,-191.45,.83,STEEL))
    parts.append(screw(x+4.12,-191.46,z))
    # The fixed leaf steps back off the door face onto the original frame.
    for dz in (-3.5,3.5):
        profile=[(-3.58,-194.99),(-2.14,-194.99),(-1.16,-191.96),(.12,-191.46),
                 (.06,-190.78),(-1.71,-191.18),(-2.75,-194.27),(-3.58,-194.27)]
        rings=[[(x+u,v,z+dz+h) for u,v in profile] for h in (-.92,.92)]
        parts.append(mesh_object("Frame-side return",rings,material(STEEL)))
    return joined(parts,STEEL)


def palm_pad(cx):
    x=cx+18.5;z=54.;face=-193.13
    sections=[]
    for dz,hx,reach in [(-5.20,1.55,.38),(-5.00,2.03,.61),(-4.51,2.65,.74),(-3.83,2.96,.81),
                         (-2.44,3.00,.85),(-2.25,3.00,.69),(-2.06,3.00,.85),
                         (.02,3.02,.89),(.21,3.02,.70),(.40,3.02,.89),
                         (2.38,2.99,.85),(2.55,2.99,.70),(2.74,2.99,.83),
                         (3.83,2.93,.79),(4.51,2.59,.71),(5.00,1.99,.56),(5.20,1.51,.38)]:
        prof=[(-hx+.17,-.11),(hx-.17,-.11),(hx,.08),(hx-.16,reach-.19),
              (hx-.55,reach-.04),(0,reach),(-hx+.55,reach-.04),(-hx+.16,reach-.19),(-hx,.08)]
        sections.append([(x+u,face+v,z+dz) for u,v in prof])
    return mesh_object("Low rubber closing pad",sections,material(RUBBER),True)


def vent(x):
    zc=30.8;face=-192.15
    blade=[]
    for dz,height,width in ((-6.50,.04,.34),(-6.04,.34,.68),(-5.42,.80,.96),(-4.76,1.,1.),
                            (4.76,1.,1.),(5.42,.80,.96),(6.04,.34,.68),(6.50,.04,.34)):
        sec=[(-2.09,-.19),(-1.62,-.16),(-1.10,.23*height),(.63*width,.70*height),
             (.72*width,.97*height),(.38*width,1.07*height),(-1.02,.69*height),(-1.75,.18*height),(-2.09,.06)]
        blade.append([(x+u,face+v,zc+dz) for u,v in sec])
    lip=mesh_object("Pressed vent lip",blade,material(PAINT))
    # A short dark return leaves an actual slit to the existing frame behind it.
    wall=[(1.60,-.36),(1.82,-.18),(1.91,-.28),(1.63,-1.82),(1.38,-1.82),(1.38,-1.62),(1.50,-1.62)]
    back=mesh_object("Vent inner return",[[(x+u,face+v,zc+d) for u,v in wall] for d in (-5.84,5.84)],material(RUBBER))
    return joined([back,lip],RUBBER)


def worktop_front(row):
    lo,hi=np.asarray(row['boundsMin']),np.asarray(row['boundsMax'])
    def tier(z,xset,back,front,r):
        xmin,xmax=lo[0]+xset,hi[0]-xset
        ymin,ymax=lo[1]+back,hi[1]-front
        return [(x,y,z) for x,y in ring_rect((xmin+xmax)/2,(ymin+ymax)/2,(xmax-xmin)/2,(ymax-ymin)/2,r,7)]
    skin=[(103.56,1.75,.54,3.42,2.1),(103.61,1.60,.42,3.15,2.2),
          (103.97,.82,.36,1.03,2.55),(104.23,.40,.33,.45,2.65),
          (104.62,.11,.32,.13,2.72),(105.05,0,.30,0,2.78),
          (106.75,0,.28,0,2.78),(107.22,.10,.32,.13,2.70),
          (107.68,.36,.42,.49,2.63),(107.95,.67,.54,.96,2.54),(108.0,.91,.59,1.28,2.46)]
    shell=mesh_object("Folded worktop nose", [tier(*p) for p in skin],material(COUNTER))
    support=[(100.,1.15,.62,2.83,2.05),(100.29,.93,.44,2.45,2.17),
             (100.70,.81,.40,2.22,2.23),(102.66,.81,.37,2.22,2.23),
             (102.99,1.03,.39,2.56,2.15),(103.18,1.54,.42,3.46,2.06),
             (103.82,1.63,.40,3.72,2.02)]
    carrier=mesh_object("Inset under-rail", [tier(*p) for p in support],material(STEEL))
    return joined([shell,carrier],COUNTER)
