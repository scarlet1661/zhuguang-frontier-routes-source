"""Six shingled liners for the three visible manoeuvring outlets on the MAIN986 roof."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
lab=here.parents[1]
sys.path.insert(0,str(here.parent))
from K01Nozzle832.model import build as io

ev=lab/"Automation/Evidence"
base=ev/"K01Port18Study/client-model-r1"
out=ev/here.name/"model"
read=lambda p:json.loads(p.read_bytes())
stations=read(base/"stations.json")
targets={"fore-port-upper","fore-starboard-upper","side-starboard"}
parts=read(base/"manifest.json")["parts"]

def basis(site):
    if site["name"].startswith("side-"):
        return np.array([[-24.,0,18],[8.,0,9]])
    return np.array([[25.,0,0],[0,15.,0]])

def build(site,mesh,materials):
    center=np.array(site["exit"]);axis=np.array(site["axis"])
    frame=basis(site)
    orient=np.sign(np.cross(*frame)@axis)
    def course(angles,radii,depths,slots):
        radial=np.column_stack([np.cos(angles),np.sin(angles)])@frame
        grid=np.stack([center+np.broadcast_to(r,len(angles))[:,None]*radial+
                       np.broadcast_to(d,len(angles))[:,None]*axis for r,d in zip(radii,depths)])
        around=np.gradient(grid,axis=1)
        if np.isclose(angles[-1]-angles[0],math.tau):
            around[:,-1]=around[:,0]=(grid[:,1]-grid[:,-2])*.5
        strip=io.norm(np.cross(around[:-1],grid[1:]-grid[:-1]))*orient
        normals=np.concatenate([strip[:1],io.norm(strip[:-1]+strip[1:]),strip[-1:]])
        uv=np.stack(np.broadcast_arrays(angles[None,:]/math.tau,np.linspace(0,1,len(radii))[:,None]),axis=-1)
        payload=np.concatenate([grid,normals,uv,uv],axis=-1)
        for i,slot in enumerate(slots):
            for j in range(len(angles)-1):
                mesh.add(payload[[i,i,i+1,i+1],[j,j+1,j+1,j]],materials.index(slot))
        return grid
    # The surrounding liner and paint return are installed geometry. Everything
    # we add fits inside their 0.971-radius inner boundary.
    angles=np.linspace(0,math.tau,97)
    course(angles,[.962,.962,.946,.921,.897,.700,.566,.499],
           [-5.,-1.75,-1.30,-1.32,-2.1,-5.3,-7.95,-9.55],
           ["Overlap","Skirt","Skirt","Overlap","Well","Well","Well"])
    # Dark bottom of the bore, set behind the rolled inner faces and forward of the stock seat floor.
    radial=np.column_stack((np.cos(angles),np.sin(angles)))@frame
    for j in range(len(angles)-1):
        p=center-axis*9.62
        mesh.facet([p,p+.521*radial[j],p+.521*radial[j+1]],axis)
        mesh.slots[-1]=materials.index("Well")
    for i in range(6):
        u=np.linspace(0,1,21)
        angular=(i+.13)*math.tau/6+.017+u*(math.tau/6-.034)
        tip=.625+.073*u
        crown=.34-.94*u**3
        contact=.16*np.sin(u*np.pi)**2
        grid=course(angular,
            [.946,.939,.924,.888,tip+.103,tip+.048,tip+.015,tip,tip-.008,.564+.024*u,.538+.018*u],
            [-2.32,-1.46,-1.16,-1.02,crown-.27+contact,crown+contact,crown-.06,crown-.43,crown-1.48,-6.54,-7.55],
            ["Overlap","Skirt","Skirt","Skirt","Skirt","NoseEdge","NoseEdge","Overlap","Well","Overlap"])
        # Close the cut sides with a narrow return. The seam shows the shadow
        # of the underlying sleeve; no exposed one-sided paper edge.
        for end in (0,-1):
            cross=grid[:,end,:]
            facing=np.sin(angular[end])*frame[0]-np.cos(angular[end])*frame[1]
            facing*=1 if end==0 else -1
            back=cross-axis*.42
            for j in range(len(cross)-1):
                start=len(mesh.faces)
                mesh.facet([cross[j],cross[j+1],back[j+1],back[j]],facing)
                mesh.slots[start:]=[materials.index("Overlap")]*(len(mesh.faces)-start)

def coordinates(raw,row):
    return (raw["V"]*[100.,-100.,100.]+row["pivot"])[raw["corners"].reshape(-1,3)]

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(exist_ok=True,parents=True)
    io.HERE=out;io.ASSET="/Game/Wayfarer"
    rows={};facts={}
    for side,no in (("port",2527),("starboard",2528)):
        key=f"part_{no:05d}";old=parts[key]
        src=base/old["fbx"]; assert sha256(src.read_bytes()).hexdigest()==old["sha256"]
        raw=io.source.batch_models(src,{key})[key]
        mesh=io.read_surface(raw,100,np.array(old["pivot"]))
        assert len(mesh.faces)==old["triangles"]
        old_faces=np.array(mesh.faces);old_slots=np.array(mesh.slots)
        relevant=[s for s in stations if side in s["name"].split("-")]
        # Each old metal part contains five distant stations; keep the others intact.
        mid=old_faces[:,:,:3].mean(axis=1)
        ds=np.stack([np.linalg.norm(mid-np.array(s["exit"]),axis=1) for s in relevant])
        assert np.max(ds.min(0))<36
        label=ds.argmin(0)
        changed=np.array([s["name"] in targets for s in relevant])[label]
        mesh.faces=list(old_faces[~changed]);mesh.slots=list(old_slots[~changed])
        kept=len(mesh.faces)
        mats=dict(old["slotAssets"],Skirt="/Game/K01ShellMatch830/Materials/MI_K01_Graphite",
                  NoseEdge="/Game/K01ShellMatch830/Materials/MI_K01_SkirtMetal",
                  Well="/Game/K01ShellMatch830/Materials/MI_K01_VentWell")
        material_names=list(mats)
        changed_sites=[s for s in relevant if s["name"] in targets]
        for site in changed_sites:
            build(site,mesh,material_names)
        name="batch_013_"+key
        io.ORIGINS[name]=np.array(old["pivot"])
        row=io.register(name,mesh,mats,list(raw["UV"]),old["sha256"],dict(retainedTriangles=kept))
        new=io.source.batch_models(out/row["fbx"],{name})[name]
        new_mesh=io.read_surface(new,100,np.array(row["pivot"]))
        retained=np.array(new_mesh.faces[:kept])
        assert np.allclose(old_faces[~changed,:,:3],retained[:,:,:3],atol=.0005,rtol=0)
        assert np.array_equal(old_faces[~changed,:,6:],retained[:,:,6:])
        assert np.array_equal(old_slots[~changed],new_mesh.slots[:kept])
        mats_old=parts[key.replace(str(no),str(no-2))]
        liner=io.source.batch_models(base/mats_old["fbx"],{mats_old["part"]})[mats_old["part"]]
        def tree(tris):
            return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(),np.arange(tris.size//3).reshape(-1,3).tolist(),all_triangles=True)
        sleeve_tree=tree(coordinates(liner,mats_old))
        for site in changed_sites:
            center=np.array(site["exit"]);axis=np.array(site["axis"])
            all_tris=coordinates(new,row)
            tris=all_tris[np.linalg.norm(all_tris.mean(axis=1)-center,axis=1)<40]
            metal=tree(tris);frame=basis(site)
            hits=[]
            for q in ([0,0],[.2,0],[-.2,0],[0,.2],[0,-.2]):
                p=center+np.array(q)@frame
                contact=metal.ray_cast(p+axis*30,-axis,60)[0]
                assert contact is not None
                hits.append(round(float((p-np.array(contact))@axis),3))
            intersections=len(metal.overlap(sleeve_tree))
            assert min(hits)>9.4 and intersections==0,(site["name"],hits,intersections)
            facts[site["name"]]=dict(exit=site["exit"],axis=site["axis"],petals=6,
                                     installedSleeveCrossings=intersections,throatDepthCm=hits)
        rows[name]=row
    assert set(facts)==targets
    (out/"manifest.json").write_text(json.dumps(dict(parts=rows,stations=facts),indent=2))

if __name__=="__main__":main()
