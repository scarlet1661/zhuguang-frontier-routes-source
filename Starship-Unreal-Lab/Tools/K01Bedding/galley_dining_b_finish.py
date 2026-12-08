"""Shipping feedback on B: smooth turned vessels and inlay hob zones in a dark solid top."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0,str(Path(__file__).resolve().parent))
import galley_dining_b as kit

geo=kit.geo
ROOT=geo.STUDY/'galley-dining-b'
OUT=ROOT/'finish/model'
PRIOR=ROOT/'galley/model'
HOB='mat_0230'
ZONE='mat_0111'


def top_with_inlays():
    p=geo.Part('Finish hotplate')
    kit.plate(p,(-147.9,-86.65,-250.55,-193.2),1.55,108.16,108.70,kit.FRAME)
    kit.plate(p,(-147.57,-86.98,-250.22,-193.52),1.36,108.69,109.01,kit.DARK)
    # Keep the original gasket and bevel. Replace only the broad top face with a constrained
    # triangulation. Once the three disks are removed, the printed rings share real boundaries.
    perimeter=p.f.pop();p.m.pop()
    z=109.01; circles=[]; holes=[];plane_ids=list(perimeter);limit=len(perimeter)
    boundaries=[list(range(limit))]
    for x,y,r in ((-131.5,-226.,11.6),(-103.9,-230.7,9.42),(-105.,-207.4,8.76)):
        outer=p.loop([(x+r*math.cos(i*math.tau/72),y+r*math.sin(i*math.tau/72),z) for i in range(72)])
        boundaries.append(list(range(len(plane_ids),len(plane_ids)+72)));plane_ids.extend(outer)
        circles.append((x,y,r)); holes.append(outer)
    v,_,tri,orig,_,in_face=delaunay_2d_cdt([Vector(p.v[i][:2]) for i in plane_ids],[],boundaries,0,.000008,True)
    assert len(v)==len(plane_ids) and all(len(o)==1 for o in orig)
    added=0
    for t,regions in zip(tri,in_face):
        if set(regions)=={0}:
            assert len(t)==3
            p.face([plane_ids[orig[i][0]] for i in t],HOB);added+=1
    assert added>200
    for outer,(x,y,r) in zip(holes,circles,strict=True):
        inner=p.loop([(x+(r-1.05)*math.cos(i*math.tau/72),y+(r-1.05)*math.sin(i*math.tau/72),z) for i in range(72)])
        for i in range(72):
            j=(i+1)%72;p.face([outer[i],outer[j],inner[j],inner[i]],ZONE)
        p.face(inner,HOB)
    obj=kit.emit(p)
    return obj,{'ringWidthCm':1.05,'outerRadiiCm':[c[2] for c in circles],'faceZcm':z,
                'overlappingSkinBelowRings':False,'sharedTopTrianglesOutsideZones':added,
                'materialOfDeck':HOB,'materialOfInlays':ZONE,'samplesPerCircle':72}


def connected_faces(mesh):
    adjacent=[[] for _ in mesh.vertices]
    for e in mesh.edges:
        a,b=e.vertices;adjacent[a].append(b);adjacent[b].append(a)
    comp={};islands=[]
    for i in range(len(adjacent)):
        if i in comp:continue
        todo=[i];group=[];index=len(islands);comp[i]=index
        while todo:
            u=todo.pop();group.append(u)
            for v in adjacent[u]:
                if v not in comp:comp[v]=index;todo.append(v)
        islands.append((group,[]))
    for f in mesh.polygons:islands[comp[f.vertices[0]]][1].append(f)
    return islands


def cylinder_normals(obj,number):
    mesh=obj.data
    xyz=np.array([v.co[:] for v in mesh.vertices]);normals=[f.vector.copy() for f in mesh.corner_normals]
    changed=0;done=0;max_error=0.
    for indices,faces in connected_faces(mesh):
        vv=xyz[indices];lo=vv.min(0);hi=vv.max(0);cc=(lo+hi)/2
        if abs((hi[0]-lo[0])-(hi[1]-lo[1]))>.001:continue  # Riveted saucepan handle has a non-axial swept grip.
        done+=1
        for f in faces:
            if len(f.vertices)!=4 or abs(f.normal.z)>.99999:continue
            center=f.center;radial=Vector((center.x-cc[0],center.y-cc[1],0)).normalized()
            rho=math.copysign(math.sqrt(max(0.,1.-f.normal.z*f.normal.z)),radial.dot(f.normal))
            f.use_smooth=True
            for i in f.loop_indices:
                v=mesh.vertices[mesh.loops[i].vertex_index].co
                r=Vector((v.x-cc[0],v.y-cc[1],0)).normalized()
                n=Vector((r.x*rho,r.y*rho,f.normal.z)).normalized();normals[i]=n
                max_error=max(max_error,math.degrees(f.normal.angle(n)));changed+=1
    assert done=={179:1,1343:2,1345:3,1347:5}[number] and changed>0,(number,done,changed)
    mesh.normals_split_custom_set(normals);mesh.update();assert mesh.has_custom_normals
    assert np.array_equal(xyz,np.array([v.co[:] for v in mesh.vertices]))
    return {'turnedIslands':done,'radiallySmoothedCorners':changed,'largestCorrectedAngleDeg':round(max_error,3),
            'meshPositionsIdentical':True,'profileAngleAndRimCreasesRetained':True}


def main():
    OUT.mkdir(exist_ok=True,parents=True);src=PRIOR/'K01-Galley-Dining-B.blend'
    before=json.loads((PRIOR/'geometry.json').read_bytes());native=json.loads((ROOT/'native-reopen.json').read_bytes())
    assert before['blendSha256']==geo.digest(src)
    bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0
    keys={179:'B09 ',1343:'B10 ',1345:'B03 ',1347:'B04 '}
    vessels={n:next(o for o in bpy.context.scene.objects if o.name.startswith(prefix)) for n,prefix in keys.items()}
    for o in list(bpy.context.scene.objects):
        if o not in vessels.values():bpy.data.objects.remove(o,do_unlink=True)
    stats={};objects=[]
    hob,checks=top_with_inlays()
    for n,obj in [(178,hob),*vessels.items()]:
        key='part_%05d'%n
        if n!=178:stats[key]=cylinder_normals(obj,n)
        obj.name=obj.data.name=key;objects.append(obj)
    editable=OUT/'K01-Galley-Ceramic-and-Spun-Finish.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(editable));geo.OUT=OUT
    out=geo.export(objects)
    for key,row in out.items():
        stock=native[key]; source=[cell[0] for cell in stock['materials']]
        row['sourceTriangles']=sum(stock['lods'][0]['counts']);row['sourceSlots']=source
        row['bindings']={};row['sha256']=geo.digest(OUT/'fbx'/(Path(row['asset']).name+'.fbx'))
        assert set(source)<=set(row['slots'])
        if key!='part_00178':assert row['triangles']==row['sourceTriangles']
    data={'design':'Shipping finish: rolled highlights, flush ceramic hob inlays','assets':out,'hob':checks,'turnedVessels':stats,
          'firstVersionGeometrySHA256':geo.digest(PRIOR/'geometry.json'),'blendSha256':geo.digest(editable),'installed':False}
    (OUT/'geometry.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print('K01 galley finish',checks,stats,flush=True)


if __name__=='__main__': main()
