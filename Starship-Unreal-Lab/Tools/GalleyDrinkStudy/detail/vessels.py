"""Form the thermos and the hollow glazed cup for the existing B seats."""
import math
from functools import lru_cache

import numpy as np
from mathutils.bvhtree import BVHTree
from forms import (KETTLE, CUP, STEEL, RUBBER, GLAZE, DRINK, material, mesh_object,
                   turned, radial_frame, in_plane, handle_sweep, ring_rect, rod, joined)


def carafe(stock):
    mesh=stock.data
    mesh.calc_loop_triangles()
    tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],
                              [f.vertices[:] for f in mesh.loop_triangles],all_triangles=True)

    @lru_cache(maxsize=1024)
    def seat_radius(a):
        hit=tree.ray_cast((KETTLE[0],-KETTLE[1],118.01),(math.cos(a),-math.sin(a),0),30)
        assert hit[0] is not None,a
        return hit[3]

    handle_angle=148.
    axis=radial_frame(handle_angle)
    pour=math.radians(handle_angle-180)
    cardinal=seat_radius(0.)
    # Height, side radius, amount of the original rounded-square form, reach of the formed spout.
    outer=[(113.,9.13,.80,0),(113.19,9.65,.83,0),(113.88,10.42,.87,0),
           (114.88,11.13,.95,0),(115.24,11.31,.96,0),(115.42,11.39,.96,0),
           (115.58,11.26,.96,0),(115.80,11.31,.97,0),(116.44,11.75,1,0),
           (117.50,12.12,1,0),(119.0,12.28,1,0),(122.3,12.30,.99,0),
           (132.9,12.05,.97,0),(136.75,11.77,.92,0),(137.38,11.63,.90,0),
           (137.58,11.38,.89,0),(137.92,11.36,.89,0),(138.10,11.59,.89,0),
           (138.53,11.57,.87,0),(139.34,11.35,.77,.06),(140.55,10.77,.58,.40),
           (141.68,9.86,.37,1.18),(142.61,8.91,.18,2.40),(143.26,8.24,.05,3.59),
           (143.89,8.05,0,4.48),(144.45,8.12,0,5.26),(144.70,8.36,0,5.51),
           (144.91,8.36,0,5.61),(145.02,8.20,0,5.56)]
    inside=[(144.94,7.99,0,5.45),(144.68,7.89,0,5.26),(144.03,7.80,0,4.41),
            (143.18,7.88,.01,3.46),(142.10,8.52,.15,2.0),(140.5,9.72,.46,.38),
            (138.0,10.55,.68,0),(119.4,11.29,.86,0),(115.42,9.54,.78,0),
            (114.80,8.95,.75,0)]
    def radius(angle,w,square,lip):
        da=math.atan2(math.sin(angle-pour),math.cos(angle-pour))
        lobe=math.cos(min(abs(da)/math.radians(37),1.)*math.pi/2)**2
        return w*(1+square*(seat_radius(angle)/cardinal-1))+lip*lobe
    rings=[]
    for z,w,square,lip in outer+inside:
        ring=[]
        for a in np.linspace(0,math.tau,64,endpoint=False):
            r=radius(float(a),w,square,lip)
            da=math.atan2(math.sin(a-pour),math.cos(a-pour))
            # The centre of the rolled bill drains lower than its sides.
            trough=math.exp(-(da/math.radians(12))**2)*lip*.105
            ring.append((KETTLE[0]+r*math.cos(a),KETTLE[1]+r*math.sin(a),z-trough))
        rings.append(ring)
    body=mesh_object("Pressed double-wall carafe and integral pouring bill",rings,material(STEEL),True)
    body.data.materials.append(material(RUBBER))
    for f in body.data.polygons:
        if f.center.z < 115.53:
            f.material_index=1

    def side(z,a):
        params=[np.interp(z,[q[0] for q in outer],[q[i] for q in outer]) for i in (1,2,3)]
        return radius(a,*params)
    def foot(label,z0,w,h):
        rings=[]
        for depth,cut in ((-.18,.18),(-.02,.03),(.19,0),(.68,.20),(.77,.39)):
            ring=[]
            for u,v in ring_rect(0,0,w/2-cut,h/2-cut,.79-cut,4):
                z=z0+v
                a=math.radians(handle_angle)+u/side(z,math.radians(handle_angle))
                r=side(z,a)+depth
                ring.append((KETTLE[0]+r*math.cos(a),KETTLE[1]+r*math.sin(a),z))
            rings.append(ring)
        return mesh_object(label,rings,material(STEEL),True)
    upper=side(138.48,math.radians(handle_angle))+.48
    lower=side(123.98,math.radians(handle_angle))+.48
    p1=foot("Upper formed handle lug",138.48,5.20,4.35)
    p2=foot("Lower formed handle lug",123.98,4.95,3.70)
    handle=handle_sweep("Continuous insulated carafe D handle",KETTLE,axis,[
        ([(upper,138.48),(upper+1,138.55),(20.7,139.25),(22.1,138.90)],(1.98,.85),(1.88,.92),6),
        ([(22.1,138.90),(24.38,138.28),(24.8,137.20),(24.85,135.3)],(1.88,.92),(1.88,1.16),7),
        ([(24.85,135.3),(24.95,131.9),(24.5,127.55),(23.6,125.58)],(1.88,1.16),(1.76,1.10),10),
        ([(23.6,125.58),(23.05,124.38),(22.00,123.85),(20.33,123.74)],(1.76,1.10),(1.42,.82),6),
        ([(20.33,123.74),(18.7,123.64),(lower+1,123.85),(lower,123.98)],(1.42,.82),(1.69,.70),6)
    ],RUBBER,16)
    handle.data.materials.append(material(STEEL))
    for f in handle.data.polygons:
        c=np.array((f.center.x,-f.center.y))
        dist=(c-KETTLE)@axis[0]
        if dist < (19.85 if f.center.z>130 else 18.95):
            f.material_index=1

    # A captive button sits down in a dished lid. Scallops are restricted to the unscrewing rim.
    cap_rings=[]
    cap_profile=[(142.84,7.40,0),(143.15,7.59,0),(144.65,7.59,0),
                 (144.84,7.82,.07),(145.06,8.10,.12),(145.39,8.14,.26),
                 (146.36,8.12,.35),(146.65,7.94,.31),(146.80,7.64,.22),
                 (146.92,6.4,.05),(146.82,4.9,0),(146.65,4.58,0),
                 (145.95,4.35,0),(145.76,3.92,0)]
    for z,r,cut in cap_profile:
        ring=[]
        for a in np.linspace(0,math.tau,64,endpoint=False):
            radius_=r-cut*(.5+.5*math.cos(6*(a-pour)))**2
            ring.append((KETTLE[0]+radius_*math.cos(a),KETTLE[1]+radius_*math.sin(a),z))
        cap_rings.append(ring)
    stopper=mesh_object("Captive scalloped stopper",cap_rings,material(RUBBER),True)
    rocker=[]
    for r,z,w,h in [(-3.20,146.42,1.50,.32),(-2.97,146.48,1.74,.40),
                     (0,146.76,1.92,.52),(3.92,147.23,2.08,.55),
                     (4.34,147.30,2.08,.43),(4.68,147.38,2.08,.55),
                     (5.00,147.43,2.07,.43),(5.36,147.48,2.04,.55),
                     (6.45,147.55,1.88,.52),(6.78,147.51,1.55,.34)]:
        rocker.append([in_plane(KETTLE,axis,r,s,z+v) for s,v in ring_rect(0,0,w,h,.23,3)])
    lever=mesh_object("Thumb rocker above the recessed lid well",rocker,material("mat_0020"),True)
    pivot=rod("Lid rocker pivot",[in_plane(KETTLE,axis,-1.86,y,146.50) for y in (-2.27,-2.21,2.21,2.27)],
              [.38,.46,.46,.38],material(STEEL),14)
    return body,joined([stopper,lever,pivot],RUBBER),joined([handle,p1,p2],RUBBER)


def mug():
    # The last stations turn back into the vessel: full wall thickness, inner floor and a real rim.
    profile=[(113.0,5.62),(113.04,5.90),(113.26,6.02),(113.64,6.08),
             (114.01,6.12),(114.55,6.31),(116.80,6.56),(120.0,6.88),
             (126.0,7.20),(130.30,7.44),(132.12,7.50),(132.54,7.53),
             (132.81,7.54),(133.03,7.46),(133.13,7.28),(133.08,7.11),
             (132.92,6.99),(132.66,6.95),(131.75,6.95),(130.0,6.91),
             (126.,6.68),(120.,6.37),(116.1,6.04),(115.31,5.85),
             (114.90,5.42),(114.72,4.78)]
    body=turned("Glazed cup with open rolled rim and inner floor",CUP,profile,GLAZE,56)
    a=radial_frame(28.)
    handle=handle_sweep("Ceramic finger loop with flared roots",CUP,a,[
        ([(6.82,129.95),(7.70,129.98),(8.81,130.10),(10.16,130.32)],(1.93,1.40),(1.39,.90),6),
        ([(10.16,130.32),(13.37,130.86),(14.63,129.91),(14.67,127.58)],(1.39,.90),(1.30,.98),8),
        ([(14.67,127.58),(14.72,124.44),(13.79,121.70),(12.34,121.11)],(1.30,.98),(1.10,.89),9),
        ([(12.34,121.11),(10.69,120.44),(9.50,122.06),(8.30,122.53)],(1.10,.89),(1.16,.86),7),
        ([(8.30,122.53),(7.86,122.70),(7.3,122.70),(6.60,122.69)],(1.16,.86),(1.62,1.27),4)
    ],GLAZE,16)
    # This dark surface sits inside the glaze and rises at the wall only.
    drink=turned("Recessed liquid and meniscus",CUP,
                 [(129.95,6.89),(130.66,6.925),(130.70,6.915),(130.59,6.75),
                  (130.54,6.52),(130.53,5.98)],DRINK,56)
    return body,drink,handle
