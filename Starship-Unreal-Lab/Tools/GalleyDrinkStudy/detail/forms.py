"""Centimetre section tools for the K-01 galley vessels; coordinates below are in ship space."""
from pathlib import Path
import math
import sys

import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[3]
BASE = LAB / "Automation/Evidence/K01GalleyDrinkStudy/cradles-b"
OUT = BASE / "detail-r1"
sys.path.insert(0, str(LAB / "Tools/PilotSeat756"))
from sections import mesh_object, ring_rect, rod, solid

STEEL = "mat_0002"
RUBBER = "mat_0000"
GLAZE = "mat_0131"
DRINK = "mat_0132"
KETTLE = np.array((-111., -266.))
CUP = np.array((-74., -245.))
MIRROR = np.array((1., -1., 1.))


def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def circle(center, radius, height, n=48):
    return [(center[0]+radius*math.cos(a),center[1]+radius*math.sin(a),height)
            for a in np.linspace(0,math.tau,n,endpoint=False)]


def turned(label, center, profile, finish, n=48):
    return mesh_object(label,[circle(center,r,z,n) for z,r in profile],material(finish),True)


def radial_frame(degrees):
    a = math.radians(degrees)
    return np.array((math.cos(a),math.sin(a))),np.array((-math.sin(a),math.cos(a)))


def in_plane(center, axis, r, across, z):
    d,t = axis
    x,y = center + r*d + across*t
    return (x,y,z)


def handle_sweep(label, center, axis, curves, finish, n=14):
    """Cubic centreline with an elliptical grip section and broadened tangential mounting ends.

    Each segment includes radius and height for four control points, with the two end sections.
    """
    path = []
    for span,(points,s0,s1,count) in enumerate(curves):
        p = np.array(points,dtype=float)
        for u in np.linspace(0,1,count+1)[int(span>0):]:
            v=1-u
            pos=v**3*p[0]+3*v*v*u*p[1]+3*v*u*u*p[2]+u**3*p[3]
            d=3*(v*v*(p[1]-p[0])+2*v*u*(p[2]-p[1])+u*u*(p[3]-p[2]))
            d/=np.linalg.norm(d)
            along=np.array((-d[1],d[0]))
            e=u*u*(3-2*u)
            width,thickness=(1-e)*np.array(s0)+e*np.array(s1)
            ring=[]
            for a in np.linspace(0,math.tau,n,endpoint=False):
                r,z=pos+along*(thickness*math.sin(a))
                ring.append(in_plane(center,axis,r,width*math.cos(a),z))
            path.append(ring)
    return mesh_object(label,path,material(finish),True)


def joined(objects, first_slot):
    primary=next(o for o in objects if o.data.materials[0].name==first_slot)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active=primary
    bpy.ops.object.join()
    return primary


def orientable_block(label,center,axis,r0,r1,width,z0,z1,finish,corner=.5):
    rings=[]
    rmid=(r0+r1)/2
    edge=min(.20,(z1-z0)*.26)
    for z,cut in ((z0,edge),(z0+edge*.4,edge*.22),(z0+edge,0),
                  (z1-edge,0),(z1-edge*.4,edge*.22),(z1,edge)):
        rings.append([in_plane(center,axis,r,s,z) for r,s in
                      ring_rect(rmid,0,(r1-r0)/2-cut,width/2-cut,max(.11,corner-cut),4)])
    return mesh_object(label,rings,material(finish))
