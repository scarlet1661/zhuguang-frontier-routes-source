"""Form the stern closure return in the installed cumulative part_02484 FBX."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

LAB = Path(__file__).resolve().parents[2]
BASE = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-stern-surface-p4"
SRC = BASE / "fbx/part_02484.fbx"
OUT = LAB / "Automation/Evidence/K01FacetedShell828/stern"
sys.path.insert(0, str(BASE / "source"))
import k1_fbx as reader
import k6_fbxio as raw

REFLECT = np.array([100., -100., 100.])
PIVOT = np.array(next(p["origin"] for p in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"] if p["id"] == "part_02484"))
ASSET = "/Game/Wayfarer/Inspection577/K01Stern/Meshes/part_02484"
ORIGINAL = "a04263097d99d738f99ea2bd3b77f9384d47d69e30984a49aa6e01a335538e7f"

# Counterclockwise viewed in Y/Z hull coordinates. Corners stay just inside the
# existing asymmetric closure, including the more deeply clipped port shoulder.
OCT = np.array([[-223., 40.], [186., 40.], [205., 58.], [205., 228.],
                [179., 249.5], [-185., 249.5], [-242., 204.], [-242., 62.]])
CENTER = np.array([-16., 146.5])
SHRINK = np.array([.78, .71])
X0 = -1145.
DEPTH = 6.75
# (in-plane inset, fore/aft depth measured from the back cap, following strip's slot).
PROFILE = [(0.,0.,1),(1.3,.12,1),(2.25,.72,1),(7.95,.76,1),
           (9.25,1.38,1),(10.25,2.72,1),(10.90,5.83,0),(11.58,7.37,0),
           (13.70,7.37,0),(14.55,6.48,0),(15.60,6.48,0),(16.12,DEPTH,5)]


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def unit(v):
    return v/np.linalg.norm(v)


def inset(d):
    result=[]
    for i,p in enumerate(OCT):
        prev,edge=unit(p-OCT[i-1]),unit(OCT[(i+1)%len(OCT)]-p)
        a=p+np.array([-prev[1],prev[0]])*d
        b=p+np.array([-edge[1],edge[0]])*d
        result.append(a+prev*(cross(b-a,edge)/cross(prev,edge)))
    return np.asarray(result)


def array(node,name):
    return raw.value(node.one(name).props[0])


def replace(node,name,flat):
    prop=node.one(name)
    prop.props[0]=raw.array(chr(prop.props[0][0]),np.ravel(flat))


def extend(node,name,values):
    old=array(node,name)
    replace(node,name,np.concatenate((old,np.asarray(values).ravel())))


def editable(mesh,selected,group,old_count):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    geo=bpy.data.meshes.new("part_02484")
    faces=mesh["corners"].reshape(-1,3)
    geo.from_pydata(mesh["V"].tolist(),[],faces.tolist())
    geo.update()
    obj=bpy.data.objects.new(geo.name,geo)
    bpy.context.collection.objects.link(obj)
    obj.location=PIVOT/REFLECT
    for slot in mesh["slots"]:
        geo.materials.append(bpy.data.materials.new(slot))
    for i,p in enumerate(geo.polygons):
        p.material_index=int(mesh["mat"][i])
        p.use_smooth=True
    for name,uv in mesh["UV"].items():
        layer=geo.uv_layers.new(name=name)
        layer.uv.foreach_set("vector",np.asarray(uv.flatten(),dtype=np.float32))
    geo.normals_split_custom_set(mesh["N"].tolist())
    zones={name:old_count+np.flatnonzero(np.array(group)==name) for name in set(group)}
    zones["original-panel-field"]=np.flatnonzero(selected)
    for name,ids in zones.items():
        obj.vertex_groups.new(name=name).add(np.unique(faces[ids]).tolist(),1.,"REPLACE")
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Stern-Closure.blend"))


def build():
    assert sha256(SRC.read_bytes()).hexdigest()==ORIGINAL
    base=reader.batch_models(SRC)["part_02484"]
    tri=base["corners"].reshape(-1,3).copy()
    selected=base["mat"]==5
    src_world=base["V"]*REFLECT+PIVOT
    cap=tri[selected]
    counts=Counter(tuple(sorted((int(i),int(j)))) for face in cap for i,j in zip(face,np.roll(face,-1)))
    rim_ids=sorted({v for edge,n in counts.items() if n==1 for v in edge})
    assert len(cap)==160 and len(rim_ids)==160
    points=list(src_world)
    appended=[]
    material=[]
    group=[]
    def new(p):
        points.append(np.array(p))
        return len(points)-1
    def face(a,b,c,slot,zone):
        # Reversed Y in the file makes +X geometric winding in UE coordinates face aft.
        pa,pb,pc=points[a],points[b],points[c]
        n=np.cross(pb-pa,pc-pa)
        assert np.linalg.norm(n)>1e-6,(a,b,c,zone)
        appended.append((a,b,c) if n[0]>=0 else (a,c,b))
        material.append(slot)
        group.append(zone)

    # Preserve all old surface attributes and every outside triangle. Give the
    # closure its own old outline one skin thickness inside the new frame.
    inner_ids={}
    for i in np.unique(cap):
        p=src_world[i].copy()
        p[0]+=DEPTH
        p[1:]=CENTER+(p[1:]-CENTER)*SHRINK
        inner_ids[i]=new(p)
    for i in np.flatnonzero(selected):
        tri[i]=[inner_ids[k] for k in tri[i]]

    def angles(indices):
        return np.array([(np.arctan2(*(points[i][1:]-CENTER)[::-1])+2*np.pi)%(2*np.pi) for i in indices])

    def stitch(outside,inside,slot,zone):
        # Preserve all original, nonuniform hull-edge samples, including slight
        # nonconvexity of the legacy outline, without putting T joints at the rim.
        outer=list(np.array(outside)[np.argsort(angles(outside))])
        inner=list(np.array(inside)[np.argsort(angles(inside))])
        indices=outer+inner
        coords=[Vector(points[i][1:]) for i in indices]
        polygons=[list(range(len(outer))),list(range(len(outer),len(indices)))]
        vertices,edges,faces,original,_,owners=delaunay_2d_cdt(coords,[],polygons,0,1e-7)
        for tri,owner in zip(faces,owners):
            if 0 not in owner or 1 in owner:continue
            assert len(tri)==3 and all(len(original[i])==1 for i in tri)
            face(*(indices[original[i][0]] for i in tri),slot,zone)

    rings=[]
    for d,depth,slot in PROFILE:
        polygon=inset(d)
        rail=[]
        # Change the actual axial depth at each miter. Shallow V-pressed joins
        # continue over the crown but die away at the shoulders of the reveal.
        pressed=.82*min(1.,max(0.,d/2.25),max(0.,(10.9-d)/2.2))
        for i,p in enumerate(polygon):
            q=polygon[(i+1)%8]
            tip=.90/np.linalg.norm(q-p)
            for t,extra in [(0.,pressed),(tip,0.),(1.-tip,0.)]:
                rail.append(new([X0+depth+extra,*(p+(q-p)*t)]))
        rings.append(rail)
    stitch(rim_ids,rings[0],1,"outer-skirt")
    for i in range(len(rings)-1):
        a,b=rings[i:i+2]
        for j in range(len(a)):
            k=(j+1)%len(a)
            face(a[j],a[k],b[k],PROFILE[i][2],"fold")
            face(a[j],b[k],b[j],PROFILE[i][2],"fold")
    stitch(rings[-1],[inner_ids[k] for k in rim_ids],5,"closure-margin")
    points=np.array(points)
    appended=np.array(appended)
    local=(points-PIVOT)/REFLECT
    final_faces=np.concatenate((tri,appended))
    final_mat=np.concatenate((base["mat"],material))
    # The two planar transition bands cannot overlap or leave slivers.
    for tag,expected in (("outer-skirt",rim_ids),("closure-margin",rings[-1])):
        fs=appended[np.array(group)==tag]
        area=.5*np.cross(points[fs[:,1]]-points[fs[:,0]],points[fs[:,2]]-points[fs[:,0]])[:,0].sum()
        def surface(inds):
            q=points[np.array(inds)[np.argsort(angles(inds))],1:]
            return .5*np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1))
        target=surface(expected)-surface(rings[0] if tag=="outer-skirt" else [inner_ids[k] for k in rim_ids])
        assert abs(area-target)<.01,(tag,area,target)

    doc=raw.read(SRC)
    geo=next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    extend(geo,"Vertices",local[len(src_world):])
    encoded=final_faces.copy()
    encoded[:,-1]=-encoded[:,-1]-1
    replace(geo,"PolygonVertexIndex",encoded)
    edges=list(array(geo,"Edges"))
    def edge(i):
        f,c=divmod(int(i),3)
        return tuple(sorted((final_faces[f,c],final_faces[f,(c+1)%3])))
    pairs={edge(i) for i in edges}
    for i in range(final_faces.size):
        e=edge(i)
        if e not in pairs:edges.append(i);pairs.add(e)
    replace(geo,"Edges",edges)
    replace(geo.one("LayerElementMaterial"),"Materials",final_mat)
    coords=local[appended]
    ab,ac=coords[:,1]-coords[:,0],coords[:,2]-coords[:,0]
    norms=np.cross(ab,ac)
    norms/=np.linalg.norm(norms,axis=1)[:,None]
    normlayer=geo.one("LayerElementNormal")
    n0=len(array(normlayer,"Normals"))//3
    extend(normlayer,"Normals",norms)
    extend(normlayer,"NormalsIndex",np.repeat(np.arange(n0,n0+len(norms)),3))
    uvs=[]
    for uv_id,uvlayer in enumerate(geo.find("LayerElementUV")):
        uvname=raw.value(uvlayer.one("Name").props[0]).decode()
        owner_uv=base["UV"][uvname].reshape(-1,3,2)[selected]
        world_flat=src_world[cap].reshape(-1,3)[:,1:]
        orig_axis=np.column_stack((world_flat,np.ones(len(world_flat))))
        coef=np.linalg.lstsq(orig_axis,owner_uv.reshape(-1,2),rcond=None)[0]
        uv=coords[:,:,[1,2]].copy()
        # Original stern UV0 is a planar projection. Continue it over the small
        # margin without introducing a UV seam at the untouched inner coating.
        if uv_id==0:
            ids=np.array(group)=="closure-margin"
            flat=(points[appended[ids]][:,:,1:]-CENTER)/SHRINK+CENTER
            uv[ids]=flat@coef[:2]+coef[2]
        else:
            uv*=.01
        uv0=len(array(uvlayer,"UV"))//2
        extend(uvlayer,"UV",uv)
        extend(uvlayer,"UVIndex",np.arange(uv0,uv0+len(uv)*3))
        uvs.append(uv)
    for uv,t,b in zip(uvs,geo.find("LayerElementTangent"),geo.find("LayerElementBinormal")):
        v1=uv[:,1]-uv[:,0];v2=uv[:,2]-uv[:,0]
        den=v1[:,0]*v2[:,1]-v2[:,0]*v1[:,1]
        assert min(abs(den))>1e-14
        tang=(ab*v2[:,1:2]-ac*v1[:,1:2])/den[:,None]
        binorm=(ac*v1[:,0:1]-ab*v2[:,0:1])/den[:,None]
        for layer,name,data in ((t,"Tangents",tang),(b,"Binormals",binorm)):
            data/=np.linalg.norm(data,axis=1)[:,None]
            extend(layer,name,np.repeat(data,3,axis=0))
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    fbx=OUT/"fbx/part_02484.fbx"
    fbx.write_bytes(raw.write_bytes(doc))
    result=reader.batch_models(fbx)["part_02484"]
    others=np.flatnonzero(~selected)
    assert np.array_equal(result["V"][:len(base["V"])],base["V"])
    assert np.array_equal(result["corners"].reshape(-1,3)[others],base["corners"].reshape(-1,3)[others])
    assert np.array_equal(base["N"],result["N"][:len(base["N"])])
    for name,old in base["UV"].items():
        assert np.array_equal(result["UV"][name][:len(old)],old)
    newpos=result["V"][result["corners"].reshape(-1,3)[len(tri):]]
    normals=np.cross(newpos[:,1]-newpos[:,0],newpos[:,2]-newpos[:,0])
    area=np.linalg.norm(normals,axis=1)
    normals/=area[:,None]
    exported=result["N"][len(tri)*3:].reshape(-1,3,3)
    alignment=(normals[:,None,:]*exported).sum(2)
    assert alignment.min()>.99999 and area.min()>0
    bounds=np.array([points.min(0),points.max(0)])-PIVOT
    assert np.max(abs(bounds-np.array([src_world.min(0),src_world.max(0)])+PIVOT))<1e-3
    row=dict(asset=ASSET,pivot=PIVOT.tolist(),fbx="fbx/part_02484.fbx",sha256=sha256(fbx.read_bytes()).hexdigest(),
             slots=result["slots"],uvChannels=2,triangles=len(final_faces),boundsLocalCm=bounds.round(4).tolist(),
             sectionTrianglesBySlot=dict(zip(result["slots"],np.bincount(final_mat).tolist())))
    report=dict(parts={"part_02484":row},basePath=str(SRC),baseSHA256=ORIGINAL,sourceTriangles=len(tri),
                protectedTriangles=len(others),unchangedOriginalUV0andUV1Corners=len(base["corners"]),
                newTriangles=len(appended),changedOriginalTriangles=int(selected.sum()),centerSetbackCm=DEPTH,
                innerPanelOutlineShrinkYZ=SHRINK.tolist(),originalClosureEdges=160,cutCorners=4,
                miterJoints=8,grooveDepthCm=.82,existingMeshBoundsUnchanged=True,
                worldNewDetailBoundsCm=np.round([points[appended].min((0,1)),points[appended].max((0,1))],3).tolist(),
                minNewTriangleAreaCm2=round(float(area.min()*5000),3),minNormalWindingDot=round(float(alignment.min()),6),
                editableScene="K01-Stern-Closure.blend",sourceScript="Tools/FacetedShell828/stern.py",
                design="Installation return and eight-sided inset surround within the existing 160-face stern end cap.")
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    editable(result,selected,group,len(tri))
    print(json.dumps(report))


if __name__=="__main__":
    build()
