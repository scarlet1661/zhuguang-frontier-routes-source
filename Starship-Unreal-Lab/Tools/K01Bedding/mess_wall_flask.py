"""Desk B: captured steel thermos and deck-mounted rubber socket, in ship cm."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from galley_dining_meal_b import geo, emit, path_tube


X, Y, TOP = 342.3, 223.0, 86.75
STEEL, EDGE, RUBBER, CAP = "mat_0002", "mat_0238", "mat_0000", "mat_0241"
OUT = geo.STUDY / "galley-dining-b/mess-wall-flask"


def spun(part, profile, materials, closed=False, count=40):
    rings = [[(X+r*math.cos(i*math.tau/count), Y+r*math.sin(i*math.tau/count), TOP+z)
              for i in range(count)] for r,z in profile]
    assert len(materials) == len(rings) - (0 if closed else 1)
    part.loft(rings, materials[0], closed=closed, caps=not closed, materials=materials)


def turned_object(part):
    obj = emit(part)
    mesh = obj.data
    # Radial tangency for spun surfaces but preserve creases between distinct
    # stamped levels and flat end caps.
    normals = [n.vector.copy() for n in mesh.corner_normals]
    for face in mesh.polygons:
        if len(face.vertices) != 4 or abs(face.normal.z) > .99999:
            continue
        centre = face.center
        sign = 1. if face.normal.x*(centre.x-X) + face.normal.y*(centre.y+Y)>0. else -1.
        horizontal = sign*math.sqrt(max(0.,1.-face.normal.z**2))
        face.use_smooth = True
        for li in face.loop_indices:
            p = mesh.vertices[mesh.loops[li].vertex_index].co
            dx,dy = p.x-X,p.y+Y
            length = math.hypot(dx,dy)
            normals[li] = (horizontal*dx/length,horizontal*dy/length,face.normal.z)
    mesh.normals_split_custom_set(normals)
    return obj


def build_objects():
    bottle = geo.Part("B-Thermos-steel-and-cup-cap")
    # One closed profile; material breaks follow the rolled shoulders, black
    # gasket and lip of the enamel drinking cup screwed over the neck.
    profile = [(4.05,.76),(4.51,.82),(4.79,1.08),(4.82,1.51),(4.81,1.77),
               (4.84,2.02),(4.87,4.75),(4.82,16.),(4.67,18.30),
               (4.48,18.90),(4.27,19.07),(4.27,19.21),(4.63,19.30),
               (4.70,19.48),(4.67,19.66),(4.48,19.72),(4.47,19.92),
               (4.71,20.02),(4.77,20.19),(4.75,20.42),(4.54,20.55),
               (4.26,24.92),(4.17,25.29),(3.98,25.51),(3.70,25.58)]
    spun(bottle,profile,[STEEL]*9+[EDGE,RUBBER,RUBBER,EDGE,EDGE,EDGE,RUBBER,
                         CAP,CAP,CAP,CAP,CAP,CAP,CAP,CAP])
    flask = turned_object(bottle)
    # Upper cap face should be the enamel cup, not the underside's material.
    cap_id = flask.data.materials.find(CAP)
    top_face = max(flask.data.polygons,key=lambda face:face.center.z)
    top_face.material_index = cap_id

    socket = geo.Part("B-Thermos-rubber-retaining-collar")
    spun(socket,[(3.9,0.),(5.42,0.),(5.68,.15),(5.82,.39),(5.83,2.62),
                 (5.69,3.17),(5.49,3.36),(5.18,3.38),(5.04,3.23),
                 (4.99,2.96),(4.98,1.02),(4.78,.74),(3.9,.74)],
         [RUBBER]*13,closed=True)
    collar = turned_object(socket)
    # The cap itself pulls off. The grip is welded to two embossments on
    # the steel vessel; orient it towards screen-left in the aisle camera.
    grip = geo.Part("B-Thermos-folded-grip")
    pts = [(4.54,16.83),(5.28,16.83),(6.98,16.80),(7.45,16.58),
           (7.68,16.14),(7.74,15.55),(7.74,9.68),(7.66,9.18),
           (7.38,8.81),(6.96,8.65),(5.28,8.60),(4.72,8.58)]
    path_tube(grip,[(X+u,Y,TOP+z) for u,z in pts],.42,EDGE,12)
    handle=emit(grip)
    for face in handle.data.polygons:
        face.use_smooth = len(face.vertices)==4

    # Three mounting ears land at the tabletop; their fasteners sit down into
    # the plate, showing why the flask stays in place when the ship manoeuvres.
    ears = geo.Part("B-Thermos-socket-mounts")
    for deg in (28,148,268):
        a=math.radians(deg)
        def point(u,v,z):
            return (X+u*math.cos(a)-v*math.sin(a),Y+u*math.sin(a)+v*math.cos(a),TOP+z)
        contour=[(4.94,-1.16),(6.56,-1.16)]
        contour += [(6.56+1.16*math.cos(j*math.pi/8.-math.pi/2),
                     1.16*math.sin(j*math.pi/8.-math.pi/2)) for j in range(1,9)]
        contour += [(4.94,1.16)]
        ears.loft([[point(u,v,z) for u,v in contour] for z in (.012,.25)],EDGE,False,True)
        rings=[]
        for r,z in ((.52,.251),(.56,.29),(.46,.39)):
            rings.append([point(6.62+r*math.cos(j*math.tau/12),r*math.sin(j*math.tau/12),z) for j in range(12)])
        ears.loft(rings,STEEL,False,True)
    return [flask,collar,handle,emit(ears)]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    pieces=build_objects()
    bounds=[]
    parts={}
    for obj in pieces:
        v,f=geo.geometry(obj)
        bounds.extend(v)
        parts[obj.name]={"triangles":len(f),"materialSlots":[m.name for m in obj.data.materials]}
        assert len(obj.data.uv_layers)==2
    lo,hi=np.min(bounds,axis=0),np.max(bounds,axis=0)
    assert abs(lo[2]-TOP)<.001 and abs(hi[2]-TOP-25.58)<.001
    # Current flush worktop bounds at the full mounting footprint are
    # X 165..391.5, Y 200..287.7. The dining cabinet door clears below it.
    distances=[lo[0]-165.,391.5-hi[0],lo[1]-200.,287.7-hi[1]]
    assert min(distances)>14. and lo[2]>79.65
    OUT.mkdir(parents=True,exist_ok=True)
    file=OUT/"K01-Dining-Flask-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(file))
    result={"shape":"Reusable flask in a fixed socket at the left-hand end",
            "units":"ship cm","centerShipCm":[X,Y,TOP],"boundsShipCm":[lo.tolist(),hi.tolist()],
            "tabletopInsetCm":{"Xmin":distances[0],"Xmax":distances[1],
                              "front":distances[2],"back":distances[3]},
            "lowerDoorTopClearCm":round(lo[2]-79.65,2),"blendSHA256":geo.digest(file),
            "parts":parts,"triangles":sum(p["triangles"] for p in parts.values())}
    (OUT/"geometry.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print(json.dumps(result),flush=True)


if __name__=="__main__":
    main()
