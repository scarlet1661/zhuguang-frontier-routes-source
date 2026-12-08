"""Check the folded side, gasket and protected roof hardware in ship-space and at the game eye."""
import json
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Roof839.fixtures import tree, triangles, fbx, geometry, load_overlay


def main():
    rows,parts,pivots,_=geometry()
    for case in ('K01Nozzle832','K01Cowl835','K01Service838','K01Roof840'):
        load_overlay(parts,pivots,TOOLS/case/'model')
    key='part_02484'
    book=json.loads((HERE/'geometry.json').read_bytes())
    new=triangles(parts.pop(key),pivots[key])
    for k in ('part_02507','part_01908'):
        if k not in parts:
            parts.update(fbx.batch_models(TOOLS.parent/'SourceData/FBX'/rows[k]['fbx'],{k}))
    other=np.concatenate([triangles(raw,pivots.get(k,rows.get(k,{}).get('origin',[0.,0.,0.])))
                          for k,raw in parts.items()])
    scene=tree(np.concatenate((other,new)))
    fnames=np.full(len(new),'roof',dtype='<U60')
    for name,span in book['features'].items():
        i=span['firstTriangle']
        fnames[i:i+span['triangles']]=name
    current=tree(new[book['retainedTriangles']:])
    contact={}
    for k in ('part_02507','part_01908','part_02487','part_02488'):
        fixture=tree(triangles(parts[k],pivots.get(k,rows[k]['origin'])))
        contact[k]=len(fixture.overlap(current))
    sample=next(a for a in json.loads((TOOLS.parent/'Automation/Evidence/K01Roof839/shipping/after/1080/captures.json').read_bytes())['samples'] if a['file']=='haven-glass.png')
    triple=lambda s: [float(t.split('=')[1]) for t in s.split()]
    eye=Vector(triple(sample['camera']))
    pitch,yaw,roll=np.radians(triple(sample['rotation']))
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0.])
    up=np.cross(forward,right)
    focal=960/np.tan(np.radians(sample['fov']/2))
    def group(x,y):
        ray=forward+right*(x+.5-960)/focal-up*(y+.5-540)/focal
        hit,n,idx,d=scene.ray_cast(eye,Vector(ray))
        return fnames[idx-len(other)] if idx is not None and idx>=len(other) else 'other'
    probes={}
    for x in (1020,1060,1100,1150,1200,1240,1260):
        bands={}
        for y in range(428,502):
            name=group(x,y)
            if '08' in name:
                band=bands.setdefault(name,[]);band.append(y)
        probes[str(x)]={k:[min(v),max(v),len(v)] for k,v in bands.items()}
    report=dict(fbxSHA256=book['fbxSHA256'],fixtureTriangleIntersections=contact,
                photoColumns1080=probes,source='Actual MAIN839 ordinary-client boarding eye; full ship, first visible surface')
    (HERE/'projection.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':
    main()
