"""Original procedural coating stock for K01 port steel. Linear, repeatable maps in metres."""
import numpy as np
from PIL import Image,ImageDraw
import math

def printwork(where,n=1024):
    # Offcuts, honing streaks, wiped dust and orange peel are independent fields.
    # Work on a torus. Wind a 3x3 guard around the low-frequency lattice to
    # keep matching derivatives across a period at every spatial frequency.
    rnd=np.random.default_rng(369754)
    def noise(x,z=None):
        z=z or x
        base=np.pad(rnd.standard_normal((z,x)).astype('float32'),2,mode='wrap')
        scaled=Image.fromarray(base).resize((n,n),Image.Resampling.BICUBIC,box=(2,2,x+2,z+2))
        return np.array(scaled)
    rough=noise(71)*.22+noise(193)*.34+noise(472)*.23+noise(1024)*.18
    roll=noise(16,421)*.41+noise(15,754)*.2+noise(6,127)*.2
    sand=noise(11)*.44+noise(51)*.39+noise(206)*.26
    tide=noise(13)*.4+noise(4,9)*.32+noise(1,100)*.11
    haze=noise(53,8)*.27+noise(145,31)*.21+noise(311,44)*.17
    cuts=Image.new('L',(n,n))
    draw=ImageDraw.Draw(cuts)
    for i in range(198):
        angle=rnd.normal(-.13,.22) if i%4 else rnd.random()*math.pi
        x,z=rnd.random(2)*n
        length=3+rnd.exponential(18)
        value=int(rnd.uniform(35,161))
        for dx in (-n,0,n):
            for dz in (-n,0,n):
                X=x+dx;Z=z+dz
                draw.line([(X,Z),(X+length*math.cos(angle),Z+length*math.sin(angle))],fill=value,width=2 if i%9==0 else 1)
    scratch=np.asarray(cuts)*np.float32(1./255.)
    def write(name,a,b,c):
        Image.fromarray(np.rint(np.dstack((a,b,c)).clip(0,1)*255.).astype(np.uint8)).save(where/(name+'.png'))
    write('T_Rolled',.52+tide*.24+rough*.18+haze*.08-scratch*.64,.5+roll*.28+rough*.34+scratch,
          .5+sand*.27+haze*.31+rough*.15+scratch*.51)
    # The low frequency in the normal is spray irregularity, not buckled plates.
    h=(noise(31)*.052+noise(183)*.041+rough*.053+roll*.034-scratch*.22)
    u=np.roll(h,1,1)-np.roll(h,-1,1)
    v=np.roll(h,-1,0)-np.roll(h,1,0)
    scale=.5/np.sqrt(1+u*u+v*v)
    write('T_Peel',.5+u*scale,.5+v*scale,.5+scale)
