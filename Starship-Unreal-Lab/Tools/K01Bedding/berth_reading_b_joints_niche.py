"""Fit the B backrest into its column and wrap the pocket mouth over a recessed steel return."""
import json
from math import cos, exp, pi, sin
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).parent))
import reading_zone_b_niche as b

g=b.geo
OUT=g.STUDY/"berth-reading-zone-b-joints/right"


def boundary(x,z):
    centre=np.array([(b.HX0+b.HX1)*.5,(b.TOP+b.BOTTOM)*.5])
    relative=np.array([x,z])-centre
    sign=np.sign(relative)
    radius=((4.2 if relative[0]<0 else 4.4) if relative[1]<0
            else (7.6 if relative[0]<0 else 7.4))
    q=np.abs(relative)-np.array([(b.HX1-b.HX0)*.5,(b.TOP-b.BOTTOM)*.5])+radius
    pos=q.clip(min=0.)
    length=np.linalg.norm(pos)
    normal=pos/length if length>1e-8 else np.eye(2)[int(np.argmax(q))]
    return length+min(max(q),0.)-radius,sign*normal


def cloth_point(p):
    x,y,z=p
    if y < -305.: return p
    join=b.ease((x-(b.X0+.15))/17.0)
    y=(-298.28+.10*sin((z-91.)/46.*pi))*(1.-join)+y*join
    distance,_=boundary(x,z)
    if distance>=-.002:
        # Natural compression rolls the warp towards the lip at the top and sides.
        # The denser bottom cushion keeps its flatter shelf-bearing face.
        weight=.52+.48*b.ease((z-b.BOTTOM)/11.)
        y-=(1.72*exp(-distance/3.35)+.29*exp(-((distance-3.1)/2.3)**2))*weight
    return np.array((x,y,z))


def fabric(previous):
    p=g.Part("part_00153")
    src=np.array([np.asarray(v.co)*g.MIRROR for v in previous.data.vertices])
    terminal=set(np.flatnonzero(abs(src[:,1]+287.25)<.0006).tolist())
    assert len(terminal)>110
    out=[]
    for v in src:
        out.append(cloth_point(v))
    p.loop(out)
    next_boundary={}
    for face in previous.data.polygons:
        ids=list(face.vertices)
        rim=[i for i in ids if i in terminal]
        if rim:
            assert len(ids)==4 and len(rim)==2
            for i in rim:
                ii=ids.index(i)
                neigh=(ids[(ii+1)%4],ids[(ii-1)%4])
                front,= [n for n in neigh if n not in terminal]
                next_boundary[front]=i
        else:
            p.face(ids,b.CLOTH)
    # Follow the original rim edges in polygon order so the fold carries exactly
    # the original fabric contour, including its unequal upper/lower corner radii.
    neighbours={i:[] for i in next_boundary}
    for face in previous.data.polygons:
        if not any(i in terminal for i in face.vertices): continue
        refs=[i for i in face.vertices if i not in terminal]
        x,y=refs; neighbours[x].append(y);neighbours[y].append(x)
    indices=[next(iter(neighbours))]
    prev=None; current=indices[0]
    while True:
        nxt=next(n for n in neighbours[current] if n!=prev)
        if nxt==indices[0]:break
        indices.append(nxt);prev,current=current,nxt
    assert len(indices)==len(next_boundary)
    basis=np.array([p.v[i] for i in indices]);last=indices
    normals=np.array([boundary(x,z)[1] for x,_,z in basis])
    def ring(inset, y, absolute):
        points=basis.copy()
        points[:,[0,2]]-=normals*inset
        points[:,1]=y if absolute else (points[:,1]+y)
        return points
    # No piping strip. These samples describe a single folded upholstery skin.
    for inset,y,absolute in ((.57,-.24,False),(1.02,-.66,False),(1.48,-287.20,True),
                             (1.87,-288.16,True),(2.10,-289.2,True),(2.20,-290.40,True),
                             (2.17,-291.20,True)):
        cur=p.loop(ring(inset,y,absolute))
        for j,i in enumerate(last):
            k=(j+1)%len(last)
            p.face([i,last[k],cur[k],cur[j]],b.CLOTH)
        last=cur
    # The original end ring supplied its edge order and has now been replaced.
    remap={i:j for j,i in enumerate(i for i in range(len(p.v)) if i not in terminal)}
    p.v=[p.v[i] for i in remap]
    p.f=[[remap[i] for i in face] for face in p.f]
    obj=p.object()
    # The original cloth mesh is open at its wall seat. Set the outward normal
    # for its top face now, before down-folded edges acquire split normals.
    for f in obj.data.polygons:
        if abs(f.normal.y)>.30 and f.normal.y>0: f.flip()
        f.use_smooth=True
    obj.data.update()
    for uv in obj.data.uv_layers[0].data: uv.uv*=100./b.old.SWATCH_CM
    return obj


def steel_ring(inset,y):
    corners=[(b.HX1-7.4,b.TOP-7.4,7.4,0), (b.HX0+7.6,b.TOP-7.6,7.6,pi/2),
             (b.HX0+4.2,b.BOTTOM+4.2,4.2,pi),(b.HX1-4.4,b.BOTTOM+4.4,4.4,pi*1.5)]
    return [(cx+(r-inset)*cos(t+a),y,cz+(r-inset)*sin(t+a)) for cx,cz,r,t in corners
            for a in np.linspace(0,pi/2,13)]


def bezier(ctrl, steps):
    pts=np.asarray(ctrl)
    for a in np.linspace(0.,1.,steps+1):
        yield pts[0]*(1-a)**3+3*pts[1]*(1-a)**2*a+3*pts[2]*(1-a)*a*a+pts[3]*a**3


def tray_edge():
    # Plan from left rear to right rear. Its leading lip fades into the side returns.
    paths=[[(284.30,-292.1),(284.33,-287.2),(284.96,-283.1),(287.3,-280.3)],
           [(287.3,-280.3),(291.0,-275.6),(296.0,-269.0),(301.0,-266.4)],
           [(301.0,-266.4),(303.2,-265.2),(305.15,-264.6),(307.7,-264.45)],
           [(307.7,-264.45),(316.2,-263.95),(331.,-263.22),(341.8,-263.22)],
           [(341.8,-263.22),(346.1,-263.22),(349.3,-265.65),(352.6,-267.9)],
           [(352.6,-267.9),(360.1,-273.1),(367.0,-280.3),(369.9,-283.7)],
           [(369.9,-283.7),(371.0,-285.1),(371.37,-288.5),(371.38,-292.1)]]
    edge=[]
    for pts in paths:
        span=list(bezier(pts,9))
        edge.extend(span if not edge else span[1:])
    return np.array(edge)


def steel():
    p=g.Part("part_00155")
    black="mat_0000"; grey="mat_0020"; hem="mat_0002"
    profiles=[steel_ring(s,y) for s,y in [(1.96,-291.09),(2.26,-291.05),(2.52,-291.16),
              (2.67,-291.48),(2.67,-292.02),(2.67,b.LINER_Y+1.10),(3.25,b.LINER_Y)]]
    p.loft(profiles,black,False)
    p.face(p.loop(profiles[-1]),black)
    edge=tray_edge()
    # The floor is one pressed sheet. Only the shallow hem rises on the open
    # centre edge; it rolls underneath and dies into the side yields at the walls.
    path=np.vstack((edge,[[edge[-1,0],b.LINER_Y+.25],[edge[0,0],b.LINER_Y+.25]]))
    extent=np.arange(len(path))<len(edge)
    dx=np.gradient(edge,axis=0)
    n=np.column_stack([-dx[:,1],dx[:,0]])
    n/=np.linalg.norm(n,axis=1)[:,None]
    n=np.vstack((n,[[0,0],[0,0]]))
    weight=np.array([b.ease((y+287.)/17.) if e else 0. for e,(x,y) in zip(extent,path)])
    # Profile runs from underside to inner floor. A continuous rounded section
    # replaces the two flat, disconnected ends of the old retaining strip.
    sections=[]
    for offset,dz,lift in ((-.20,-.87,0),(.0,-.66,0),(.06,-.36,.33),(.02,-.12,.47),
                           (-.09,0,.51),(-.26,.04,.45),(-.39,.02,.22),(-.48,0,0)):
        at=path+n*offset*weight[:,None]
        sections.append([(x,y,b.TRAY_Z+dz+lift*w) for (x,y),w in zip(at,weight)])
    hem_start=len(p.f)
    p.loft(sections,grey,False,True,materials=[grey,grey,grey,hem,hem,grey,grey])
    obj=p.object()
    for f in obj.data.polygons:
        ys=[-obj.data.vertices[i].co.y for i in f.vertices]
        if max(ys)-min(ys)<.001 and abs(ys[0]-b.LINER_Y)<.002 and f.normal.y>0: f.flip()
        if hem_start<=f.index<hem_start+7*len(path): f.use_smooth=True
    obj.data.update()
    return obj


def main():
    if "--shelf-only" in sys.argv:
        path=OUT/"geometry.json"
        record=json.loads(path.read_bytes())
        blend=OUT/"K01-B-Joints-Upholstery.blend"
        assert g.digest(blend)==record["blendSha256"]
        bpy.ops.wm.open_mainfile(filepath=str(blend))
        bpy.context.preferences.filepaths.save_version=0
        old=bpy.data.objects["part_00155"]
        mesh=old.data
        bpy.data.objects.remove(old,do_unlink=True);bpy.data.meshes.remove(mesh)
        sill=steel()
        bpy.ops.wm.save_as_mainfile(filepath=str(blend))
        g.OUT=OUT
        row=g.export([sill])["part_00155"]
        assert row["slots"]==record["assets"]["part_00155"]["slots"]
        row["sha256"]=g.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
        record["assets"]["part_00155"]=row
        record["blendSha256"]=g.digest(blend)
        path.write_text(json.dumps(record,indent=2),encoding="utf8")
        print("Completed shelf",row["sha256"])
        return
    OUT.mkdir(parents=True,exist_ok=True)
    prior=json.loads((b.OUT/"geometry.json").read_bytes())
    blend=b.OUT/"K01-B-Books-In-Cushion.blend"
    assert g.digest(blend)==prior["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    bpy.context.preferences.filepaths.save_version=0
    orig=bpy.data.objects["part_00153"]
    originalAsset=bpy.data.objects["part_00155"]
    orig.name="B_older_cloth";originalAsset.name="B_older_shelf"
    orig.data.name="B_older_cloth";originalAsset.data.name="B_older_shelf"
    pad=fabric(orig);sill=steel()
    for old in (orig,originalAsset):
        mesh=old.data
        bpy.data.objects.remove(old,do_unlink=True);bpy.data.meshes.remove(mesh)
    revised=OUT/"K01-B-Joints-Upholstery.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(revised))
    g.OUT=OUT
    assets=g.export([pad,sill])
    for k,v in assets.items():
        if "bindings" in prior["assets"][k]: v["bindings"]=prior["assets"][k]["bindings"]
        v["sha256"]=g.digest(OUT/"fbx"/(Path(v["asset"]).name+".fbx"))
        assert v["slots"]==prior["assets"][k]["slots"]
    record=dict(assets=assets,retiredIds=[],newLensCm=prior["newLensCm"],lensAxis=prior["lensAxis"],
                ceilingTargetCm=prior["ceilingTargetCm"],blendSha256=g.digest(revised),
                testOnly=True,desktopInstalled=False,addCollision=False)
    (OUT/"geometry.json").write_text(json.dumps(record,indent=2),encoding="utf8")
    print("B joint geometries",[(n,r["triangles"],r["sha256"]) for n,r in assets.items()])


if __name__=="__main__":main()
