"""Check the new motor against the installed shelf and the spare in its parked position."""
import json
import sys
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/PumpMount739r1'
BASE=OUT.parent/'PumpCore738r3'
sys.path.insert(0,str(LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/source-p0'))
from fbx_raw import find,parse_fbx


def geometry(path,origin,yaw):
    geo=find(find(parse_fbx(path),'Objects')[0][2],'Geometry')[0][2]
    values=find(geo,'Vertices')[0][1][0]
    verts=[Vector((x*100*yaw+origin[0],-y*100*yaw+origin[1],z*100+origin[2]))
           for x,y,z in zip(values[::3],values[1::3],values[2::3])]
    faces=[]
    face=[]
    for k in find(geo,'PolygonVertexIndex')[0][1][0]:
        face.append(k if k>=0 else -1-k)
        if k<0:
            faces.append(face)
            face=[]
    return verts,faces,BVHTree.FromPolygons(verts,faces)


def main():
    verts,faces,motor=geometry(OUT/'fbx/part_01693_LOD0.fbx',(-860,-185,107),1)
    near=[v for v in verts if v.z<85.2]
    parts={}
    for name,z in [('Saddle',81.5),('Cartridge',83.5)]:
        file=BASE/('SM_K01_C02_'+name+'.fbx')
        other,_,bvh=geometry(file,(-886,-166,z),-1)
        hits=motor.overlap(bvh)
        distances=[bvh.find_nearest(v)[3] for v in near]
        distances.extend(motor.find_nearest(v)[3] for v in other)
        parts[name]=dict(intersectingFacePairs=len(hits),nearestVertexToSurfaceCm=round(min(distances),3))
        if hits:
            parts[name]['firstHitShipCm']=[list(verts[i]) for i in faces[hits[0][0]]]
    benchMin=(min(v.x+896 for v in near),min(-824-v.x for v in near),
              min(v.y+214 for v in near),min(-156-v.y for v in near))
    report=dict(trayPoseYaw=180,baselineParts='PumpCore738r3',parts=parts,
        padContactZ=round(min(v.z for v in verts),3),minBenchEdgeCm=round(min(benchMin),3))
    (OUT/'clearance.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(report,flush=True)
    assert all(p['intersectingFacePairs']==0 for p in parts.values()),parts
    assert abs(min(v.z for v in verts)-81.5)<.01 and min(benchMin)>0


if __name__=='__main__':
    main()
