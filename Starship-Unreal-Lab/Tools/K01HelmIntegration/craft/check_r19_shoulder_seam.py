"""Verify the four new R19 cover joints at the measured positions and through the R18 player eyes."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
import r19_shoulder_seam as fix
from check_r13_console_wall import object_tree, native_triangles, BVHTree
from r14_console_return import height,ylimits
ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'


def digest(obj):
    return hashlib.sha256(np.asarray([list(v.co) for v in obj.data.vertices],dtype='<f4').tobytes()).hexdigest()


def visible(changed, locations):
    graph=bpy.context.evaluated_depsgraph_get()
    rows=json.loads((ev/'native-r18/source-map.json').read_bytes())['objects']
    def relevant(bb):
        a,b=np.array(bb)
        return b[0]>650 and a[0]<913 and max(abs(a[1]),abs(b[1]))>154 and b[2]>35 and a[2]<173
    trees={}
    for row in rows:
        name=row['object'];obj=bpy.data.objects.get(name)
        if obj and relevant(row['nativeBounds']):
            tr,tri=object_tree(obj,graph)
            if len(tri):trees[name]=tr
    manifest=json.loads((here.parents[2]/'SourceData/import-manifest.json').read_bytes())['parts']
    retired=set(json.loads((ev/'native-r18/shipping-flightdeck.json').read_bytes())['retire'])
    for k,tri in native_triangles([r for r in manifest if r['id'] not in retired and relevant([r['boundsMin'],r['boundsMax']])]).items():
        pts=(tri*[1,-1,1]).reshape(-1,3)
        trees[k]=BVHTree.FromPolygons(pts,np.arange(len(pts)).reshape(-1,3).tolist(),all_triangles=True)
    out={}
    for side,tag in ((-1,'Starboard'),(1,'Port')):
        eye=Vector((556.21,side*138.65,167.70));f=(Vector((646.19,side*167.98,135.40))-eye).normalized()
        r=f.cross(Vector((0,0,1))).normalized();u=r.cross(f).normalized();focal=960/math.tan(math.radians(57/2))
        for joint in fix.BREAKS:
            obj=tag+' | pressed splice and panel gasket '+str(int(joint))
            sample={}
            for loc in locations[obj]:
                q=Vector(loc)-eye;x=round(960+focal*(q@r)/(f@q));y=round(540-focal*(q@u)/(f@q))
                for dy in (-3,-2,-1,0,1,2,3):
                    ix,iy=x,y+dy
                    ray=(f+(ix+.5-960)/focal*r+(540-iy-.5)/focal*u).normalized()
                    first=(1e6,'')
                    for nm,tr in trees.items():
                        dd=tr.ray_cast(eye,ray,400)[3]
                        if dd is not None and dd<first[0]:first=(dd,nm)
                    sample[f'{ix},{iy}']=first[1]
            visible=[p for p,k in sample.items() if k==obj]
            out[obj]=dict(realPixelProbes=len(sample),hitJoint=len(visible),pixelExamples=visible[:10],
                          firstSources={n:list(sample.values()).count(n) for n in sorted(set(sample.values()))})
            print(obj, len(visible), [(p,n) for p,n in sample.items()][65:69])
            if not visible and joint==fix.BREAKS[0]:raise ValueError((obj,out[obj]))
    return out


def main():
    assert Path(bpy.data.filepath).name=='K01-flightdeck-craft-r18.blend'
    held={o.name:digest(o) for o in bpy.data.objects if o.type=='MESH' and ('folded deck return' in o.name or 'Side console | formed cabin return' in o.name)}
    changed=fix.apply();evidence={};points={}
    for side,tag in ((-1,'Starboard'),(1,'Port')):
        for x,sa,sb in zip(fix.BREAKS,('aft equipment shoulder','pillar service tray'),('pillar service tray','forward sill shoulder')):
            A,B=[bpy.data.objects[tag+' | '+k] for k in (sa,sb)]
            splice=bpy.data.objects[tag+f' | pressed splice and panel gasket {int(x)}']
            edges=[fix.sections(A)[-1],fix.sections(B)[0]]
            assert .519<(edges[1][0]-edges[0][0])<.521
            lo=max(q[1] for q in edges)+.8;hi=min(q[2] for q in edges)-.8
            light=[];leftseat=[];rightseat=[];pp=[]
            for t in range(1,80):
                y=side*(lo+(hi-lo)*t/80)
                z=height(splice,x,y,False);bl=height(A,x-.32,y,False);br=height(B,x+.32,y,False)
                light.append(min(bl,br)-z);pp.append((x,y,z))
                for m,dx,seats in ((A,-1.85,leftseat),(B,1.85,rightseat)):
                    seats.append(height(splice,x+dx,y,False)-height(m,x+dx,y,True))
            result=dict(gapCm=round(edges[1][0]-edges[0][0],5),beadBelowLipCm=[round(min(light),5),round(max(light),5)],
                        leftFootEmbedIntoReverseCm=[round(min(leftseat),5),round(max(leftseat),5)],
                        rightFootEmbedIntoReverseCm=[round(min(rightseat),5),round(max(rightseat),5)])
            assert min(light)>.025 and max(light)<.080 and min(leftseat+rightseat)>-.025 and max(leftseat+rightseat)<.055,(splice.name,result)
            evidence[splice.name]=result;points[splice.name]=pp
    assert all(digest(bpy.data.objects[n])==v for n,v in held.items())
    views=visible(changed,points)
    report=dict(changed=changed,retainedParts=list(held),mounting=evidence,geometryProjection=views)
    p=ev/'craft-r19/inspection/shoulder-seam.json';p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report,indent=1))


main()
