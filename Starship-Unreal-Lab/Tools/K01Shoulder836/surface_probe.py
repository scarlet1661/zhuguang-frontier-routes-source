"""Locate the shoulder and adjoining roof surfaces in measured service-camera pixels."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
EV = TOOLS.parent / 'Automation/Evidence'
sys.path.insert(0,str(EV / 'K01HullShellStudy/zone-plan-main831/multiview'))
from render_geometry import geometry, fbx, tri_data


def main():
    rows, parts, pivots, _ = geometry()
    for folder in (TOOLS/'K01Nozzle832/model', TOOLS/'K01Cowl835/model', HERE/'model'):
        for key, spec in json.loads((folder/'manifest.json').read_bytes())['parts'].items():
            path = folder/spec['fbx']
            assert hashlib.sha256(path.read_bytes()).hexdigest() == spec['sha256']
            parts.update(fbx.batch_models(path,{key}))
            pivots[key] = spec['pivot']
    xyz,faces,labels = [],[],[]
    count=0
    for key, mesh in parts.items():
        centers = pivots.get(key,rows.get(key,{}).get('origin',[0,0,0]))
        vertices = mesh['V']*[100,-100,100] + centers
        if vertices[:,0].min()>0 or vertices[:,0].max()<-1200 or vertices[:,1].max()<150:
            continue
        triangles, _ = tri_data(mesh)
        faces.extend((triangles+count).tolist())
        xyz.extend(vertices.tolist())
        count += len(vertices)
        slots=np.asarray(mesh['slots'])[np.repeat(mesh['mat'],mesh['sizes']-2)]
        labels.extend((key,str(slot),i) for i,slot in enumerate(slots))
    tree=BVHTree.FromPolygons(xyz,faces,all_triangles=True)
    capture=EV/'K01Shoulder836/shipping/before/1080/captures.json'
    shot=json.loads(capture.read_bytes())['samples'][0]
    def values(txt):
        return [float(pair.split('=')[1]) for pair in txt.split()]
    origin=Vector(values(shot['camera']))
    pitch,yaw,_ = np.radians(values(shot['rotation']))
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    up=np.cross(forward,right)
    focal=960/np.tan(np.radians(shot['fov']/2))
    out={}
    for x,y in ((1435,250),(1468,254),(1490,254),(1478,260),(1520,316),(1550,335),
                (1575,352),(1595,380),(1600,393),(1620,408),(1640,416),(1400,290)):
        d=Vector(forward+right*(x+.5-960)/focal-up*(y+.5-540)/focal).normalized()
        pos=origin
        layers=[]
        for _ in range(3):
            point,n,idx,_ = tree.ray_cast(pos,d)
            if idx is None:
                break
            layers.append(dict(part=labels[idx][0],slot=labels[idx][1],tri=labels[idx][2],xyz=[round(v,1) for v in point]))
            pos=point+.05*d
        out[f'{x},{y}']=layers
    dest=EV/'K01Shoulder836/review'
    dest.mkdir(exist_ok=True,parents=True)
    sha=hashlib.sha256((HERE/'model/manifest.json').read_bytes()).hexdigest()
    (dest/f'forward-surface-{sha[:8]}.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    for xy,hits in out.items():
        print(xy,hits[:2])


if __name__=='__main__':
    main()
