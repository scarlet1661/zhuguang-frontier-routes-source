"""Trace actual eye rays to the photographed R18 head pad and both sewn material zones."""
from math import tan,radians
import json
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    lab=Path(__file__).resolve().parents[3]
    ev=lab/'Automation/Evidence/K01HelmIntegration'
    cam=json.loads((lab/'Automation/Evidence/K01HelmClayOptions/k01-line-cockpit/day/cameras.json').read_bytes())['over-shoulder']
    graph=bpy.context.evaluated_depsgraph_get()
    top_eye=Vector(cam['eye'])
    matrix=cam['matrix']
    forward=-Vector([matrix[i][2] for i in range(3)])
    cameras={'over-shoulder-clean':(top_eye,top_eye+forward,cam['horizontalFov'],(100,685,730,945)),
             'seat-back-clean':(Vector((777,8,179)),Vector((579,-7,165)),84,(665,430,1220,721))}
    rows={}
    for name,(eye,target,fov,box) in cameras.items():
        fw=(target-eye).normalized()
        right=fw.cross(Vector((0,0,1))).normalized();up=right.cross(fw).normalized()
        scale=tan(radians(fov)/2)
        hits={}
        for y in range(box[1],box[3],15):
            for x in range(box[0],box[2],15):
                d=(fw+right*((2*x+1-1920)/1920*scale)+up*((1080-2*y-1)/1920*scale)).normalized()
                hit,_,_,idx,ob,_=bpy.context.scene.ray_cast(graph,eye,d)
                if not hit or ob.name!='Head | one sewn pad with loaded cheeks':continue
                obj=ob.evaluated_get(graph)
                poly=obj.data.polygons[idx]
                mat=obj.material_slots[poly.material_index].material
                hits.setdefault(mat.name,[]).append([x,y])
        if not hits:raise RuntimeError(name)
        rows[name]={'samplePitchPixels':15,'image':'craft-r18/r18/haven/1080/'+name+'.png',
                    'sampledRect1080':box,'pixelsByFirstHitCut':hits}
    out=ev/'craft-r19/seat-materials/head-pad-camera-rays.json'
    out.write_text(json.dumps(rows,indent=1),encoding='utf8')
    print({k:{m:len(s)for m,s in r['pixelsByFirstHitCut'].items()}for k,r in rows.items()})


if __name__=='__main__':
    main()
