"""Trace the front shoe/roof interface in the actual boarding camera through the complete ship."""
from pathlib import Path
import json,sys
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Roof839.fixtures import tree,triangles,geometry,load_overlay,fbx


def main():
    rows,parts,pivots,_=geometry()
    for case in ('K01Nozzle832','K01Cowl835','K01Service838','K01Roof840'):
        load_overlay(parts,pivots,TOOLS/case/'model')
    for k in ('part_02507','part_01908'):
        if k not in parts:
            parts.update(fbx.batch_models(TOOLS.parent/'SourceData/FBX'/rows[k]['fbx'],{k}))
    sources={k:triangles(v,pivots.get(k,rows.get(k,{}).get('origin',[0,0,0]))) for k,v in parts.items()}
    key='part_02484'
    before=sources.pop(key)
    rest=np.concatenate(list(sources.values()))
    camera=next(a for a in json.loads((TOOLS.parent/'Automation/Evidence/K01Roof839/shipping/after/1080/captures.json').read_bytes())['samples'] if a['file']=='haven-glass.png')
    vector=lambda s:np.array([float(t.split('=')[1]) for t in s.split()])
    eye=Vector(vector(camera['camera']))
    pitch,yaw,_=np.radians(vector(camera['rotation']))
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0.])
    up=np.cross(forward,right)
    focal=960./np.tan(np.radians(camera['fov']/2))
    frames={'840':(before,TOOLS/'K01Roof840/model')}
    if (HERE/'manifest.json').is_file():
        load_overlay(parts,pivots,HERE)
        frames['r1']=(triangles(parts[key],pivots[key]),HERE)
    report={}
    for version,(faces,folder) in frames.items():
        bvh=tree(np.concatenate((rest,faces)))
        spec=json.loads((folder/'geometry.json').read_bytes())
        labels=np.full(len(faces),'existing deck',dtype='<U60')
        for name,s in spec['features'].items():
            labels[s['firstTriangle']:s['firstTriangle']+s['triangles']]=name
        def hit(x,y):
            ray=forward+right*(x+.5-960)/focal-up*(y+.5-540)/focal
            pos,normal,i,d=bvh.ray_cast(eye,Vector(ray))
            if not pos:return None
            return (labels[i-len(rest)] if i>=len(rest) else 'other part',
                    np.array(pos).round(2).tolist(),np.array(normal).round(3).tolist())
        samples={f'{x},{y}':hit(x,y) for x,y in ((1100,473),(1150,478),(1200,485),(1200,489),
            (1210,484),(1210,487),(1210,490),(1210,493),(1220,490),(1230,488),(1240,485),
            (1250,483),(1290,469),(1300,468))}
        out={}
        for x in (1100,1150,1175,1200,1210,1220,1230,1240,1250,1260,1290,1300):
            groups={}
            for y in range(428,508):
                h=hit(x,y)
                if h and '08' in h[0]:groups.setdefault(h[0],[]).append(y)
            out[x]={k:[min(v),max(v)] for k,v in groups.items()}
        report[version]=dict(hash=spec['fbxSHA256'],samples=samples,columns=out)
    (HERE/'corner-rays.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v['samples'] for k,v in report.items()}))

if __name__=='__main__':main()
