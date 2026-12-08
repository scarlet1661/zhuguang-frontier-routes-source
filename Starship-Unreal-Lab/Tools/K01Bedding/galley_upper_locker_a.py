"""Build the K-01 flush galley cabinet in ship centimetres; replace display parts only."""
from pathlib import Path
from math import cos, sin, pi, radians, degrees, acos
import json
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo
from build_mattress_deck import source

OUT = geo.STUDY / "galley-upper-locker-a"
FRONT = -212.2
SHELL, GASKET, ENAMEL, METAL = "mat_0018", "mat_0000", "mat_0001", "mat_0002"
N = 10


def rect(bounds, radius, depth):
    return geo.plane(geo.ring(*bounds, radius, N), depth)


def shell():
    part = geo.Part("part_00172")
    # Outside profile across the installed depth. The task light drops through the flat soffit.
    sections = [
        (-304.5,-141.35,11.35,156.1,217.9,4.3),
        (-303.3,-142.46,12.46,155.1,218.95,5.0),
        (-245.,-142.46,12.46,155.1,218.95,5.0),
        (-231.,-142.46,12.46,155.1,217.2,4.9),
        (-221.65,-142.42,12.42,155.1,214.35,4.2),
        (-217.25,-142.25,12.25,158.25,212.03,3.75),
        (-213.25,-142.04,12.04,162.21,210.95,2.75),
        (-212.48,-141.99,11.99,163.02,210.27,2.21),
        (-212.265,-141.76,11.76,163.30,210.01,1.98),
        (-212.265,-140.99,10.99,164.13,209.02,1.56),
        (-212.365,-140.84,10.84,164.28,208.87,1.43),
        (-212.65,-140.78,10.78,164.34,208.81,1.4),
        (-218.,-140.78,10.78,164.34,208.81,1.4),
        (-219.,-140.02,10.02,165.10,208.05,1.15),
    ]
    loops = [part.loop(rect((a,b,c,d),r,y)) for y,a,b,c,d,r in sections]
    bottom = 3*(N+1)-1
    for layer,(outer,inner) in enumerate(zip(loops,loops[1:])):
        for i in range(len(outer)):
            if layer==3 and i==bottom:
                continue
            j=(i+1)%len(outer)
            part.face((outer[i],outer[j],inner[j],inner[i]),SHELL)
    part.face(loops[0],SHELL)
    part.face(loops[-1],SHELL)
    # Draw the lamp rebate into the underside, with an actual hole and a backing surface.
    back,front=loops[3],loops[4]
    corners=(front[bottom+1],front[bottom],back[bottom],back[bottom+1])
    def opening(x0,x1,y0,y1,z,r):
        return part.loop([(x,y,z) for x,y in geo.ring(x0,x1,y0,y1,r,N)])
    first=opening(-123.33,-6.67,-229.45,-222.55,155.1,1.28)
    rings=[first,opening(-123.02,-6.98,-229.15,-222.85,155.37,1.0),
           opening(-123.02,-6.98,-229.15,-222.85,155.75,1.0)]
    stride=N+1
    for j,corner in enumerate(corners):
        for k in range(stride-1):
            i=j*stride+k
            part.face((corner,first[i],first[i+1]),SHELL)
        nxt=(j+1)%4
        part.face((corner,first[j*stride+N],first[nxt*stride],corners[nxt]),SHELL)
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            k=(i+1)%len(a)
            part.face((a[i],a[k],b[k],b[i]),SHELL)
    part.face(rings[-1],SHELL)
    return part.object()


def leaf_outline(x0,x1,side,inset,y):
    z0,z1=164.63+inset,208.52-inset
    x0,x1=x0+inset,x1-inset
    radii=[.43,1.36,1.36,.43] if side=="left" else [1.36,.43,.43,1.36]
    base=((x1,z1,-1,-1),(x0,z1,1,-1),(x0,z0,1,1),(x1,z0,-1,1))
    pts=[]
    for k,((x,z,xs,zs),r0) in enumerate(zip(base,radii)):
        r=max(.09,r0-inset)
        for i in range(N+1):
            ang=(k+i/N)*pi/2
            pts.append((x+xs*r+r*cos(ang),y,z+zs*r+r*sin(ang)))
    return pts


def leaves(side,front_id,grip_id,frame_id):
    left=side=="left"
    x0,x1=(-140.47,-65.14) if left else (-64.86,10.47)
    cx=(-129 if left else 2.3)
    direction=-1 if left else 1
    part=geo.Part(front_id)
    def outline(inset,y):
        return leaf_outline(x0,x1,side,inset,y)
    def well(hw,hh,r,y,shift=0.):
        return rect((cx+shift-hw,cx+shift+hw,185-hh,185+hh),r,y)
    # The forward cap is a single painted sheet with the finger cup pierced all the way through.
    part.loft([well(2.52,7.38,1.22,FRONT),outline(.32,FRONT),
               outline(.136,FRONT-.036),outline(.038,FRONT-.128),outline(0,FRONT-.29),
               outline(0,FRONT-1.62),outline(.14,FRONT-1.62),outline(.14,FRONT-.325),
               outline(.205,FRONT-.209),outline(.32,FRONT-.15),
               well(2.525,7.385,1.225,FRONT-.15)],ENAMEL)
    # Closed, pressed cup. The load-bearing outboard wall overhangs the bowl slightly.
    # Satin metal is confined to the undercut, the visible mouth keeps the surrounding enamel.
    grip=geo.Part(grip_id)
    def bottom(x,z):
        return FRONT-2.91-.115*direction*(x-cx)
    profile=[well(1.39,6.0,.82,bottom,direction*.02),
             well(1.67,6.36,.98,lambda x,z:bottom(x,z)+.16,direction*.05),
             well(1.94,6.61,1.05,FRONT-2.31,direction*.09),
             well(1.89,6.72,1.09,FRONT-1.40,-direction*.11),
             well(1.79,6.82,1.10,FRONT-.68,-direction*.20),
             well(1.95,6.92,1.12,FRONT-.39,-direction*.08),
             well(2.13,7.06,1.15,FRONT-.185),
             well(2.32,7.21,1.18,FRONT-.066),
             well(2.48,7.34,1.20,FRONT-.043),
             well(2.48,7.34,1.20,FRONT-.27),
             well(2.37,7.19,1.18,FRONT-.40),
             well(2.16,6.92,1.12,FRONT-.83),
             well(2.25,6.81,1.10,FRONT-2.46,direction*.10),
             well(1.62,6.21,.92,lambda x,z:bottom(x,z)-.23,direction*.02)]
    # Retain each measured die profile. Insert a tangent-continuous sample halfway
    # between the interior stations, with coordinate-wise monotone derivatives.
    inner=np.asarray(profile[:9])
    delta=np.diff(inner,axis=0)
    slopes=np.zeros_like(inner)
    slopes[0],slopes[-1]=delta[0],delta[-1]
    d0,d1=delta[:-1],delta[1:]
    np.divide(2*d0*d1,d0+d1,out=slopes[1:-1],where=d0*d1>0)
    sampled=[]
    layer_ids=[]
    for k,points in enumerate(profile[:-1]):
        sampled.append(points)
        layer_ids.append(k)
        if k<8:
            sampled.append(.5*(inner[k]+inner[k+1])+.125*(slopes[k]-slopes[k+1]))
            layer_ids.append(k)
    sampled.append(profile[-1])
    rings=[grip.loop(points) for points in sampled]
    grip.face(rings[0],ENAMEL)
    grip.face(rings[-1],"mat_0233")  # Original K01 coated backing, on the reverse of the cup.
    for k,a,b in zip(layer_ids,rings,rings[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a)
            x=.5*(grip.v[a[i]][0]+grip.v[a[j]][0])
            metal=(2<=k<=4 and (x-cx)*direction>1.25) or k>=9
            mat=GASKET if k==12 else (METAL if metal else ENAMEL)
            grip.face((a[i],a[j],b[j],b[i]),mat)  # The back turned edge is gasket-lined.
    frame=geo.Part(frame_id)
    fx0=x0-.05 if left else x0-.12
    fx1=x1+.12 if left else x1+.05
    bounds=(fx0,fx1,164.46,208.69)
    def seal(i,y):
        return rect((bounds[0]+i,bounds[1]-i,bounds[2]+i,bounds[3]-i),max(.32,1.23-i*.4),y)
    frame.loft([seal(0,FRONT-1.96),seal(.12,FRONT-1.75),seal(1.04,FRONT-1.75),
                seal(1.35,FRONT-2.03),seal(1.35,FRONT-4.85),seal(0,FRONT-4.85)],GASKET)
    return part.object(),grip.object(),frame.object()


def stock_lens():
    vertices,polys,_=source("part_00177")
    data=bpy.data.meshes.new("Installed task light diffuser")
    data.from_pydata((vertices*geo.MIRROR).tolist(),[],polys.tolist())
    data.materials.append(geo.material("mat_0022"))
    obj=bpy.data.objects.new("part_00177_installed_reference",data)
    bpy.context.scene.collection.objects.link(obj)
    obj["referenceOnly"]=True
    return obj


def finishing_normals(obj):
    # Smooth by corner angle across connected tangent patches. Broad door skin
    # polygons keep their geometric normal even at a triangulated opening.
    from collections import defaultdict
    from mathutils import Vector
    mesh=obj.data
    incident=defaultdict(list)
    edges=defaultdict(list)
    locked={}
    weights={}
    norms={p.index:p.normal.copy() for p in mesh.polygons}
    for p in mesh.polygons:
        ids=list(p.vertices)
        co=[mesh.vertices[i].co for i in ids]
        locked[p.index]=(len(ids)>4 or
            (obj.name in ("part_00174","part_00176") and
             any(all(abs(-v.y-y)<.0004 for v in co) for y in (FRONT,FRONT-.15))) or
            (obj.name=="part_00172" and (
             all(abs(-v.y+212.265)<.0004 for v in co) or
             all(abs(v.z-155.1)<.0004 for v in co))))
        p.use_smooth=True
        for j,(vertex,loop) in enumerate(zip(ids,p.loop_indices)):
            incident[vertex].append((p.index,loop))
            weights[(p.index,vertex)]=(co[j-1]-co[j]).angle(co[(j+1)%len(ids)]-co[j])
            edge=tuple(sorted((vertex,ids[(j+1)%len(ids)])))
            edges[edge].append(p.index)
    neighbors=defaultdict(list)
    threshold=cos(radians(78 if obj.name in ("part_01340","part_01341") else 58))
    for (v1,v2),faces in edges.items():
        if len(faces)==2:
            a,b=faces
            if norms[a].dot(norms[b])>=threshold:
                for v in (v1,v2):
                    neighbors[v,a].append(b)
                    neighbors[v,b].append(a)
    custom=[None]*len(mesh.loops)
    def blend(faces,v):
        value=Vector((0,0,0))
        for f in faces:
            value+=norms[f]*weights[f,v]
        return value.normalized()
    for v,entries in incident.items():
        left=set(f for f,_ in entries)
        loopids=dict(entries)
        while left:
            cluster={left.pop()}
            queue=list(cluster)
            while queue:
                for f in neighbors[v,queue.pop()]:
                    if f in left:
                        left.remove(f)
                        cluster.add(f)
                        queue.append(f)
            anchors=[f for f in cluster if locked[f]]
            cohesive=anchors and all(norms[f].dot(norms[anchors[0]])>.99999 for f in anchors)
            normal=blend(anchors if cohesive else cluster,v)
            for f in cluster:
                custom[loopids[f]]=tuple(norms[f] if locked[f] else normal)
    mesh.normals_split_custom_set(custom)
    mesh.update()
    assert mesh.has_custom_normals
    locked_alignment=[norms[p.index].dot(mesh.corner_normals[i].vector)
                      for p in mesh.polygons if locked[p.index] for i in p.loop_indices]
    smooth=sum(norms[p.index].dot(mesh.corner_normals[i].vector)<.999
               for p in mesh.polygons if not locked[p.index] for i in p.loop_indices)
    assert smooth and (not locked_alignment or min(locked_alignment)>.999995),obj.name
    return {"customCornerNormals":len(custom),"smoothCurvedCorners":smooth,
            "lockedPlanarCorners":len(locked_alignment),
            "worstPlanarNormalErrorDegrees":round(degrees(acos(max(-1,min(1,min(locked_alignment))))),4)
                                         if locked_alignment else None}


def inspect_fbx_normals(path):
    from build_mattress_deck import bedding
    from importlib import reload
    tree,_=reload(bedding.fbx2json).parse(str(path),use_namedtuple=True)
    objects=next(e for e in tree.elems if e.id==b"Objects")
    geom=next(e for e in objects.elems if e.id==b"Geometry")
    normal=next(e for e in geom.elems if e.id==b"LayerElementNormal")
    fields={e.id:e.props[0] for e in normal.elems if e.props}
    values=np.asarray(fields[b"Normals"]).reshape(-1,3)
    magnitudes=np.linalg.norm(values,axis=1)
    assert len(values)>0 and abs(magnitudes-1).max()<.001
    return {"layer":"LayerElementNormal","vectors":len(values),
            "mapping":fields[b"MappingInformationType"].decode(),
            "reference":fields[b"ReferenceInformationType"].decode()}


def audit(objects):
    trees={}
    checks={}
    for obj in objects:
        verts,tris=geo.geometry(obj)
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        if obj.get('referenceOnly'):
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
        bad=sum(not edge.is_manifold for edge in bm.edges)
        bm.free()
        assert not bad,(obj.name,bad)
        used={f.material_index for f in obj.data.polygons}
        assert used==set(range(len(obj.data.materials))), (obj.name,used)
        area=min(t.area for t in obj.data.loop_triangles)
        assert area>1.e-6,(obj.name,area)
        checks[obj.name]={"openOrNonManifoldEdges":bad,"minimumTriangleAreaCm2":round(area,7)}
        trees[obj.name]=BVHTree.FromPolygons(verts.tolist(),tris,all_triangles=True)
    def front_hit(x,z):
        hits=[]
        for name,tree in trees.items():
            p,_,_,distance=tree.ray_cast((x,-180,z),(0,-1,0))
            if p is not None: hits.append((distance,name,p.y))
        _,name,y=min(hits)
        return name,y
    assert front_hit(-129,185)[0]=="part_01341" and front_hit(2.3,185)[0]=="part_01340"
    depths=[round(FRONT-front_hit(x,185)[1],3) for x in (-129,2.3)]
    assert all(2.8<d<3.0 for d in depths)
    for x,name in [(-100.,"part_00176"),(-30.,"part_00174")]:
        assert front_hit(x,185)[0]==name
    # Sheet and pressed cup mate around a fine perimeter joint; neither obstructs the other.
    for door,grip in (("part_00174","part_01340"),("part_00176","part_01341")):
        assert not trees[door].overlap(trees[grip]), (door,grip)
    assert not trees["part_00172"].overlap(trees["part_00177_installed_reference"])
    return {"perPart":checks,"stockLensShellIntersections":0,"frontFingerPocketDepthsCm":depths,
            "centreGapCm":.28,"topSideClearanceCm":.29,"taskLightRebateDepthCm":.65,
            "frontCm":FRONT,"fingerCentresUEcm":[[-129,FRONT,185],[2.3,FRONT,185]]}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    # The released CF760 doors and grips supersede the Unity-source FBX LOD0.
    # Use the actual native baseline, independently verified against its release
    # manifest. Keep the stock material table so all old lower LODs remain valid.
    native_path=OUT/"diagnostics/source-native.json"
    stock=json.loads(native_path.read_bytes())
    previous=json.loads((geo.LAB/"Automation/Evidence/K01CabinLockers760/geometry.json").read_bytes())["assets"]
    for part,native in stock.items():
        row=geo.rows[part]
        source=previous.get(part,row)
        assert native["sourceTriangles"]==source["triangles"] and native["slots"]==source["slots"],part
        assert native["asset"]=="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+part
        geo.rows[part]={**row,"triangles":native["sourceTriangles"],"slots":native["slots"]}
    ob=[shell(),*leaves("left","part_00176","part_01341","part_00175"),
        *leaves("right","part_00174","part_01340","part_00173")]
    lens=stock_lens()
    palette={SHELL:(.278,.34,.37),GASKET:(.09,.14,.15),ENAMEL:(.612,.651,.624),
             METAL:(.52,.56,.55),"mat_0022":(.95,.92,.82)}
    for name,rgb in palette.items():
        mat=geo.material(name)
        mat.diffuse_color=(*rgb,1.)
        mat.roughness=.41 if name==ENAMEL else .55
        mat.metallic=.82 if name==METAL else 0.
    shading={o.name:finishing_normals(o) for o in ob}
    checked=audit([*ob,lens])
    checked['shading']=shading
    scene=OUT/"K01-Galley-Overhead-A.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    geo.OUT=OUT
    assets=geo.export(ob)
    for name,entry in assets.items():
        fbx=OUT/"fbx"/(Path(entry["asset"]).name+".fbx")
        entry["sha256"]=geo.digest(fbx)
        shading[name]["verifiedInFBX"]=inspect_fbx_normals(fbx)
    report={"design":"Flush folded double wall cabinet, variant A",
            "blendSha256":geo.digest(scene),"assets":assets,"geometry":checked,
            "addCollision":False,"desktopInstalled":False,"originalDiffuser":"part_00177",
            "nativeBaselineSha256":geo.digest(native_path),"previousDoorsAndGrips":"K01CabinLockers760"}
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("BUILT",[(name,entry["triangles"]) for name,entry in assets.items()],checked,flush=True)


if __name__=="__main__":
    main()
