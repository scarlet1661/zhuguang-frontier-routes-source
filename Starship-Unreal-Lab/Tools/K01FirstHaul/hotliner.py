"""Removable K01 tail liners. Carrier, rolled outside skin and wear inserts share
one section, not alpha transfers. The illuminated hub and controller stay original.
"""
from cowling43 import Kit,at,mirrored
from dataclasses import replace
from presswork import tri_skin
import numpy as np

# Axial station, liner land, outer jacket radius. Leaves the original light
# (r62.5), central spider and live plume independent of the replaceable sleeve.
LAND=[(-1196.,64.7,108.),(-1202.,67.,110.5),(-1210.,73.2,111.5),(-1224.,88.6,113.),
      (-1236.,103.9,115.),(-1240.,109.,116.)]
def rings():
    k=Kit('JetThroat')
    main=[(x,r)for x,r,u in LAND]+[(x,u)for x,r,u in LAND[::-1]]
    k.turn(main,0.,360.,'toolGrip','cast housing')
    # The forward edge bears on the existing 110 cm shoulder; reflect the
    # colour of adjacent nickel and hot copper separately, with a dark lap.
    k.turn([(-1205.,110.),(-1205.,113.),(-1207.,113.8),(-1210.5,113.8),(-1211.,113.2),(-1211.,110.)],0.,360.,'toolCast','heel')
    k.turn([(-1210.95,111.1),(-1211.6,113.),(-1213.4,113.15),(-1213.9,112.6),(-1213.9,111.)],0.,360.,'toolSteel','seal')
    k.turn([(-1236.,106.8),(-1236.,114.),(-1240.,116.15),(-1241.6,115.5),(-1242.5,114.1),(-1243.,112.),(-1242.5,109.),(-1241.5,107.9),(-1239.,106.2)],0.,360.,'bronze','rolled exit')
    k.turn([(-1238.9,106.4),(-1241.5,108.2),(-1242.52,109.3),(-1242.62,108.26),(-1242.,107.15),(-1240.2,105.52)],0.,360.,'toolBand','inner roll')
    k.turn([(-1198.,64.3),(-1198.,66.),(-1202.,68.),(-1204.,66.),(-1203.,63.6),(-1201.,62.2),(-1199.7,62.2)],0.,360.,'bronze','root')
    # Offset the outer seams by half a panel. The lip ring from cowling43
    # continues to retain this whole set, and the latch stays on the old barrel.
    for i in range(12):
        c=30.*i
        k.turn([(-1215.,111.8),(-1215.,113.),(-1216.,114.15),(-1229.7,115.8),
                (-1232.,115.56),(-1232.5,115.),(-1232.5,114.)],
               c-14.8,c+14.8,'toolCast','shield')
    return k.skin()

def liners():
    # Curved thermal tiles. Six bays are aligned with the existing radial
    # spokes. Each takes four inserts, supported across the entire rear face.
    # The bevel and the flange are rolled along the actual bell, in cm.
    v=[];idx=[];mats=[];groups=[]
    for i in range(24):
        center=7.5+15.*i
        loops=[]
        for a in (-7.28,-7.08,-6.7,-5.,-3.,-1.,1.,3.,5.,6.7,7.08,7.28):
            # Relieve a real gap for expansion. Keep an insulating edge
            # inside each sector instead of alternating whole paint colours.
            lift=np.clip((abs(a)-6.7)*1.65,0.,1.)*.71
            span=[(-1203.4,66.95),(-1203.4,65.14+lift),(-1205.,65.52+lift),
                (-1210.,69.62+lift),(-1219.,78.12+lift),(-1227.,87.26+lift),
                (-1238.2,101.78+lift),(-1239.45,104.23+lift),(-1239.45,108.74)]
            loops.append([at(x,r,a+center)for x,r in span]+
                         [at(x,r,a+center)for x,r in [(-1236.,104.08),(-1224.,88.78),(-1210.,73.38),(-1204.,68.72)]])
        # Explicit end rings avoid an overlapping fan across the curved side.
        for j,section in enumerate(loops):
            m=len(section);start=len(v)
            v.extend(section)
            if j==0:continue
            for b in range(m):
                t=start+b;u=start+(b+1)%m
                idx.extend([(t-m,u-m,u),(t-m,u,t)])
                finish='toolOxide' if 2<=b<=5 else ('toolCast' if b in (1,6,7) else 'toolGrip')
                mats.extend([finish,finish])
                groups.extend([i*32+(4 if b in (2,3,4,5) and 1<j<11 else b+8)]*2)
        # Ends are triangulated in their own axial/radial plane.
        for side in [0,1]:
            start=len(v)-m*(1 if side else len(loops))
            for strip in [(0,1,2),(0,2,12),(12,2,3),(12,3,11),(11,3,4),(11,4,10),
                          (10,4,5),(10,5,9),(9,5,6),(9,6,8),(8,6,7)]:
                idx.append(tuple(start+b for b in (strip if side else strip[::-1])))
                mats.append('toolGrip');groups.append(i*32+27+side)
    p=np.asarray(v);t=np.asarray(idx)
    a,b,c=p[t].transpose(1,0,2)
    if np.einsum('ij,ij->',a,np.cross(b,c))<0:t=t[:,::-1]
    twice=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    if np.min(twice)<.0001:raise ValueError('sliver on liner')
    return tri_skin('Wear',p,t,mats,groups)
def fitted():
    for obj in (rings(),liners()):
        yield obj
        yield mirrored(obj)
