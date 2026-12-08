"""Read the actual FBXs. Measure the three-dimensional joint and the pilot's clear forward rays."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Canopy851 import aperture as geometry

def highest(mesh,station):
    a=mesh.reshape(-1,3)
    b=np.roll(mesh,-1,axis=1).reshape(-1,3)
    take=(a[:,1]-station)*(b[:,1]-station)<0
    a,b=a[take],b[take]
    p=a+(b-a)*((station-a[:,1])/(b[:,1]-a[:,1]))[:,None]
    return p[np.argmax(p[:,2])]

def project(cam, angles, fov, points):
    pitch,yaw=np.deg2rad(angles)
    f=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    rel=points-cam
    return [960,540]+np.column_stack((rel@right,-rel@np.cross(f,right)))/(rel@f)[:,None]*960/np.tan(np.deg2rad(fov/2))

def main():
    _,old=geometry.scene()
    for i in [126,129,2278,2281]:
        k=f'part_{i:05}'
        r=geometry.rows[k]
        old[k]=geometry.native_tri(geometry.source.batch_models(geometry.DATA/'FBX'/r['fbx'],{k})[k],r['origin'])
    new=old.copy()
    for k,r in json.loads((HERE/'model/manifest.json').read_bytes())['parts'].items():
        owner=k[-10:] if k.startswith('batch_') else k
        new[owner]=geometry.native_tri(geometry.source.batch_models(HERE/'model'/r['fbx'],{k})[k],r['pivotCm'])
    y=[5.,80.,140.,172.,204.,212.,225.,241.9]
    cameras={'boarding':([1266.193,2310.751,515.188],[-8.435337,-120.825222],76),
             'fore':([1480.,580.,620.],[-25.390811,-144.811257],50)}
    pilot=Vector((725,0,187))
    eye_results=[]
    summary={}
    for label,scene in [('MAIN851',old),('MAIN852',new)]:
        edge=np.array([highest(scene['part_01822'] if n<180 else scene['part_01821'],n) for n in y])
        entry={'upperEdgeShipCm':edge.round(2).tolist()}
        for name,(camera,angles,fov) in cameras.items():
            pts=project(camera,angles,fov,edge)
            chord=pts[-1]-pts[0]
            heights=(pts-pts[0])@np.array([-chord[1],chord[0]])/np.linalg.norm(chord)
            entry[name]=dict(edgePixels=pts.round(2).tolist(),maximumChordDeviationPx=float(np.max(abs(heights))))
        center=geometry.tre([scene['part_01822']])
        covers=geometry.tre([v for k,v in scene.items() if k not in geometry.pane])
        clear=set()
        for i,(a,b,c) in enumerate(old['part_01822']):
            for j in range(1,15):
                for k in range(1,16-j):
                    ray=(Vector(a+(b-a)*j/16+(c-a)*k/16)-pilot).normalized()
                    if center.ray_cast(pilot,ray,3500)[0] is not None and covers.ray_cast(pilot,ray,3500)[0] is None:
                        clear.add((i,j,k))
        eye_results.append(clear)
        summary[label]=entry
    a,b=eye_results
    summary['pilot']=dict(oldClear=len(a),retained=len(a&b),lost=len(a-b),gained=len(b-a))
    if a-b:
        all_parts={k:geometry.tre([v]) for k,v in new.items()}
        for i,j,k in sorted(a-b):
            p,q,r=old['part_01822'][i]
            target=p+(q-p)*j/16+(r-p)*k/16
            ray=(Vector(target)-pilot).normalized()
            hits=sorted((distance,key,tuple(round(x,2) for x in loc)) for key,tree in all_parts.items()
                        for loc,_,_,distance in [tree.ray_cast(pilot,ray,3500)] if loc is not None)
            print('lost',target.round(2).tolist(),hits[:3])
    review=geometry.LAB/'Automation/Evidence'/HERE.name/'review'
    review.mkdir(exist_ok=True,parents=True)
    (review/'geometry.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    print(summary['pilot'],[(k,round(summary[k]['boarding']['maximumChordDeviationPx'],2),round(summary[k]['fore']['maximumChordDeviationPx'],2)) for k in ('MAIN851','MAIN852')])
    assert a<=b and summary['MAIN852']['boarding']['maximumChordDeviationPx']<summary['MAIN851']['boarding']['maximumChordDeviationPx']
if __name__=='__main__':main()
