"""Measure change against the R17 source, with actual mesh rays and pre/post neighbour contacts."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import r18_seat_finish as design


def shell_points(name):
    ob=bpy.data.objects[name]
    mesh=ob.data
    xyz=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',xyz.ravel())
    return xyz


def uv_signature(name):
    mesh=bpy.data.objects[name].data
    return {uv.name:hashlib.sha256(np.asarray([tuple(k.uv) for k in uv.data],np.float32).tobytes()).hexdigest()
            for uv in mesh.uv_layers}


def tree(name,graph):
    o=bpy.data.objects[name].evaluated_get(graph)
    m=o.to_mesh()
    try:
        m.calc_loop_triangles()
        p=[o.matrix_world@v.co for v in m.vertices]
        ix=[tuple(t.vertices) for t in m.loop_triangles]
        return BVHTree.FromPolygons(p,ix,all_triangles=True),np.asarray(p),ix
    finally:
        o.to_mesh_clear()


def close(a,b):
    a=np.asarray(a)
    b=np.asarray(b)
    return np.all(a.min(axis=0)<=b.max(axis=0)+.05) and np.all(b.min(axis=0)<=a.max(axis=0)+.05)


def main():
    evidence=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01HelmIntegration'
    directory=evidence/'craft-r18/seat-inspection';directory.mkdir(parents=True,exist_ok=True)
    old=json.loads((evidence/'native-r17/source-map.json').read_bytes())['objects']
    names=[design.HEAD,design.PAN,design.BACK,design.SHELL,*design.HEELS,design.CABLE]
    oldnames=set(bpy.data.objects.keys()); mats=set(bpy.data.materials.keys())
    graph=bpy.context.evaluated_depsgraph_get()
    cloth_uv={n:uv_signature(n) for n in names[:3]}
    source_xyz={n:shell_points(n) for n in names if n not in (design.CABLE,design.SHELL)}
    oldtree={n:tree(n,graph) for n in names}
    neighbours={n:[r['object'] for r in old if r['object']!=n and close(oldtree[n][1], r['nativeBounds'])]for n in names}
    cold={}
    for n in set(k for nn in neighbours.values()for k in nn)-set(names):
        cold[n]=tree(n,graph)
    oldsets={**cold,**oldtree}
    def contacts(name,sets):
        return {k:len(sets[name][0].overlap(sets[k][0])) for k in neighbours[name]}
    before={n:contacts(n,oldsets) for n in names}
    result=design.apply()
    assert set(bpy.data.objects.keys())-oldnames=={design.GLAND} and set(bpy.data.materials.keys())==mats
    assert cloth_uv=={n:uv_signature(n)for n in cloth_uv}
    new={n:tree(n,graph) for n in names+[design.GLAND]}
    newsets={**cold,**new}
    for n in names:
        for r in old:
            k=r['object']
            if k!=n and k not in neighbours[n] and close(new[n][1],r['nativeBounds']):
                neighbours[n].append(k)
                if k not in newsets:
                    newsets[k]=tree(k,graph)
                before[n][k]=0
    triggered={n:{k:[old_hits,new_hits] for k,old_hits in before[n].items()
                  if (new_hits:=len(new[n][0].overlap(newsets[k][0]))) and not old_hits} for n in names}
    gland_checks={}
    for r in old:
        k=r['object']
        if close(new[design.GLAND][1],r['nativeBounds']):
            candidate=newsets.get(k) or tree(k,graph)
            hits=len(new[design.GLAND][0].overlap(candidate[0]))
            if hits:
                gland_checks[k]=hits
    movements={}
    for n,v in source_xyz.items():
        delta=shell_points(n)-v
        movements[n]={'maximumCm':round(float(np.linalg.norm(delta,axis=1).max()),4),
                      'minAxisCm':np.round(delta.min(axis=0),4).tolist(),'maxAxisCm':np.round(delta.max(axis=0),4).tolist(),
                      'changedVertices':int(np.count_nonzero(np.linalg.norm(delta,axis=1)>1e-5))}
    # Co-location of the added grommet's root with the actual metal panel;
    # last cable segment is concentric over the full insertion depth.
    ring=bpy.data.objects[design.GLAND].data
    surface=bpy.data.objects['Seat base | formed cushion pan']
    bedding=[]
    for v in list(ring.vertices)[:48]:
        hit,p,_,_=surface.ray_cast(Vector((v.co.x,-51,v.co.z)),Vector((0,1,0)))
        assert hit
        bedding.append(v.co.y-p.y)
    foot_names=[r['object']for r in old if 'moulded sole tread with water channels' in r['object']]
    tread_bottom=min(min(r['nativeBounds'][0][2]for r in old if r['object']==n)for n in foot_names)
    heel_top=max(np.max(new[n][1][:,2])for n in design.HEELS)
    shell_change=[]
    for y,z in ((-8.7,168.),(8.7,168.),(0,171.2),(11.9,164.)):
        origin=Vector((665.,y,z)); direction=Vector((1,0,0))
        x0=oldtree[design.SHELL][0].ray_cast(origin,direction)[0]
        x1=new[design.SHELL][0].ray_cast(origin,direction)[0]
        shell_change.append([y,z,round(x0.x-x1.x,3)])
    seen={}
    for eye in ((757,-67,71),(750,-70,74),(741,-61,65),(727,-59,68),(700,-64,74)):
        start=Vector(eye)
        cast=bpy.context.scene.ray_cast
        points=[ring.vertices[i].co.copy() for i in range(0,len(ring.vertices),9)]
        first=[]
        for p in points:
            hit,where,_,_,ob,_=cast(graph,start,(p-start).normalized(),distance=(p-start).length+.01)
            if hit and ob.name==design.GLAND:
                first.append(where)
        seen[str(eye)]={'firstHitGland':len(first),'targetSamples':len(points)}
    report={'returned':result,'deformation':movements,'unchangedCoverUV':cloth_uv,'newIntersectionsBetweenPreviouslyDisjointObjects':triggered,
            'glandContacts':gland_checks,'panGasketBedOverlapCm':[round(min(bedding),4),round(max(bedding),4)],
            'cableRadiusCm':bpy.data.objects[design.CABLE].data.bevel_depth,'glandBoreRadiusCm':.542,'cableInsertionCm':1.76,
            'formedShellRiseAtYZCm':shell_change,'heelMaxZ':round(float(heel_top),3),'treadMinZ':round(float(tread_bottom),3),
            'crouchedAccessSightlineBlenderCm':seen,
            'staticHeelToTreadVerticalSeparationCm':round(float(tread_bottom-heel_top),3)}
    (directory/'source-fit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items()if k!='unchangedCoverUV'},ensure_ascii=True))
    assert not any(triggered.values()),triggered
    assert set(gland_checks)=={'Seat base | formed cushion pan'},gland_checks
    assert tread_bottom-heel_top>3
    assert any(row['firstHitGland']>10 for row in seen.values()),seen
    assert min(bedding)>.04 and max(bedding)<.06 and all(x[2]>.18 for x in shell_change[:2])


if __name__=='__main__':
    main()
