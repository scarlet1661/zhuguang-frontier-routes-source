"""Concentric outside rims for the K-01 roof display, in the existing mesh frames."""
from collections import Counter
from pathlib import Path
import json
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01RoofTurret842R4.model import build as detail

s=detail.s
SEGMENTS=160
BASE='SM_K01Def_base_T2'
TURN='SM_K01Def_yaw'


def round_normals(faces):
    # Smooth the circular direction but keep the hard boundaries between bevels.
    for tri in faces:
        if np.linalg.norm(tri[0,3:5])<.001:
            continue
        normal=tri[0,3:6].copy()
        xy=tri[:,:2]
        radial=xy/np.linalg.norm(xy,axis=1)[:,None]
        tangent=np.linalg.norm(normal[:2])*np.sign(normal[:2]@radial.mean(0))
        tri[:,3:5]=radial*tangent
        tri[:,5]=normal[2]


def fixed(roof,unit):
    body=s.Part()
    angles=np.arctan2(unit[:,1],unit[:,0])%(2*np.pi)
    # Retain the fixed belt's narrow panel breaks, ending below the circular lip.
    marks=np.arange(8)*np.pi/4.+.12
    angles=np.unique(np.r_[angles,(marks[:,None]+np.array([-.011,-.004,.004,.011])).ravel()])
    unit=np.column_stack((np.cos(angles),np.sin(angles)))
    grooves=np.clip((.011-np.min(abs(angles[:,None]-marks),axis=1))/.007,0,1)
    def fitted(r,offset):
        xy=unit*r
        z=np.array([roof.hit(x-300,y)-373 for x,y in xy])
        return s.horizon(xy,z+offset)
    foot=fitted(80.85,-.65)
    heel=fitted(81.55,.55)
    low=2.85-np.clip((-heel[:,2]-4.)*.19,0,3.8)
    sections=[(heel,s.SEAM),(s.horizon(unit*81.7,np.minimum(-1.2,heel[:,2]+1.3)),s.DARK),
              (s.horizon(unit*81.85,low-.82),s.SEAM),(s.horizon(unit*81.5,low-.38),s.SEAM)]
    for r,z,mat in [(81.6,low,'DoorReturn'),(81.65,low+.55,'DoorReturn'),
                    (80.95,11.9,'DoorReturn'),(80.68,12.44,s.RIM),
                    (80.45,12.80,'DoorReturn'),(80.09,12.82,s.SEAM),
                    (71.7,12.82,s.SEAM),(71.7,11.9,s.DARK)]:
        profile=r-.5*grooves if mat=='DoorReturn' and r>80.9 else r
        sections.append((s.horizon(unit*np.broadcast_to(profile,(len(unit),))[:,None],z),mat))
    previous=foot
    for index,(ring,mat) in enumerate(sections):
        # The recessed inner wall faces inward.
        if index==len(sections)-1:
            for i in range(len(ring)):
                j=(i+1)%len(ring)
                body.skin([previous[i],previous[j],ring[j],ring[i]],[-unit[i,0],-unit[i,1],0],mat)
        else:
            s.strip(body,previous,ring,mat,[0.,0.,-55.])
        previous=ring
    round_normals(t for t in body.faces if np.all(t[:,2]>-1.5)
                  and np.max(abs(t[:,0]*t[:,4]-t[:,1]*t[:,3]))<8.)
    s.top(body,foot,s.DARK,False)
    s.top(body,previous,s.SEAM)
    return body


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    roof_dir=TOOLS/'K01Roof840r1/model'
    row=json.loads((roof_dir/'manifest.json').read_bytes())['parts']['part_02484']
    roof=s.Roof(s.source.batch_models(roof_dir/row['fbx'],{'part_02484'})['part_02484'],row['pivot'])
    unit=s.ring2(1.,SEGMENTS)
    rotor=detail.top_plate(unit*(79.65/1.011))
    # These are the seven lofts before the deck surface, access cover and recessed fasteners.
    round_normals(rotor.faces[:7*SEGMENTS*2])
    previous=json.loads((detail.HERE/'manifest.json').read_bytes())['parts']
    rows={}
    for key,mesh in ((BASE,fixed(roof,unit)),(TURN,rotor)):
        prior=previous[key]
        slots=prior['slots']
        counts=Counter(mesh.slots)
        assert set(slots)==set(counts)
        mesh.slots=[slots.index(m) for m in mesh.slots]
        dest=HERE/prior['fbx']
        exp=s.export_surface(key,mesh,np.zeros(3),slots,['UVMap','UV1'],dest)
        verts=s.source.batch_models(dest,{key})[key]['V']*[100.,-100.,100.]
        dirs=[(-.7,.5,.68),(.9,-.67,.38),(-.21,-.43,-.78)]
        rows[key]=dict(prior,**exp,sectionTriangles=dict(counts),orientationWitnessesLocalCm=[
            verts[(verts@direction).argmax()].round(6).tolist() for direction in dirs])
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=rows),indent=2),encoding='utf8')


if __name__=='__main__':
    main()
