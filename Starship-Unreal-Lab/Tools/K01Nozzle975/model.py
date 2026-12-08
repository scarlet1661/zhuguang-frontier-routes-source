"""Six fixed formed liners per nozzle, using the current throat and the original pivot."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/"Tools"))
from K01Nozzle832.model import build as io

base = lab/"Tools/K01HullArcs867/model"
out = lab/"Automation/Evidence/K01Nozzle975/model"
# Ship-space meridian of the existing inner surface. The face rolls back into it at both ends.
xs = [-1243.,-1242.8,-1242.4,-1241.8,-1240.,-1232.,-1224.,-1215.,-1206.,-1200.]
rs = [111.1,109.5,108.1,106.8,105.5,96.,86.,76.,68.,63.5]


def tile(mesh, side, angle):
    # The first and last stations form the rolled mouth and captive aft edge.
    # The two narrow longitudinal flanges turn radially out into the old throat.
    t = np.array([0,.012,.039,.075,.14,.23,.32,.41,.5,.59,.68,.77,.86,.925,.961,.988,1.])
    stations = [(-1242.55,-.4),(-1242.30,1.30),(-1241.4,2.7),(-1239.7,3.5),
                (-1237.,3.2),(-1231.,2.8),(-1224.,2.8),(-1216.,2.3),
                (-1209.,1.8),(-1203.5,1.15),(-1202.,.55),(-1201.6,-.35)]
    grid=[]
    for i,(x,depth) in enumerate(stations):
        # A radius at each corner of the tile softens the visible mouth, preserving the barrel.
        h=np.interp(i,[0,1,2,3,8,10,11],[26.4,27.6,28.4,28.9,28.9,28.2,27.3])
        a=angle+np.radians((2*t-1)*h)
        edge=np.interp(np.minimum(t,1-t),[0,.012,.039,.075,.5],[-.55,.0,.90,1,1])
        rad=np.interp(x,xs,rs)-depth*np.maximum(edge,0)-np.minimum(edge,0)*2.7
        # A shallow broad camber across each sheet catches hangar light separately on each sector.
        rad=rad-np.sin(t*np.pi)**2*max(0,depth)*.52
        grid.append(np.column_stack(np.broadcast_arrays(x,side*(470+rad*np.cos(a)),78+rad*np.sin(a))))
    p=np.array(grid)
    du=np.gradient(p,axis=0)
    dv=np.gradient(p,axis=1)
    n=io.norm(np.cross(du,dv))*side
    if n[5,8] @ [0, -side*np.cos(angle),-np.sin(angle)] < 0:
        n=-n
    uv=np.stack(np.meshgrid(t,np.linspace(0,1,len(stations))),axis=-1)
    v=np.concatenate((p,n,uv,uv),axis=2)
    for i in range(len(stations)-1):
        for j in range(len(t)-1):
            mesh.add(v[[i,i,i+1,i+1],[j,j+1,j+1,j]],1)
    return p


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE,io.ASSET=out,"/Game/Wayfarer"
    previous=json.loads((base/"manifest.json").read_bytes())["parts"]
    rows={}
    for side,suffix in ((-1,"02515"),(1,"02516")):
        name="batch_013_part_"+suffix
        old=previous[name]
        path=base/old["fbx"]
        assert hashlib.sha256(path.read_bytes()).hexdigest()==old["sha256"]
        src=io.source.batch_models(path,{name})[name]
        pivot=np.array(old["pivot"])
        mesh=io.read_surface(src,100,pivot)
        assert len(mesh.faces)==old["triangles"]
        new=np.concatenate([tile(mesh,side,np.radians(15+60*k)).reshape(-1,3) for k in range(6)])
        io.ORIGINS[name]=pivot
        mats=dict(old["slotAssets"],K01_Liner="/Game/K01ShellMatch830/Materials/MI_K01_Graphite")
        radius=np.hypot(new[:,1]-side*470,new[:,2]-78)
        row=io.register(name,mesh,mats,list(src["UV"]),old["sha256"],dict(
            originalTriangles=old["triangles"], tileCount=6, axialExtentCm=np.ptp(new[:,0]),
            minimumVertexRadiusCm=float(radius.min()), glowDiskRadiusCm=62.5))
        assert min(radius)*np.cos(np.radians(3))>62.5
        assert row["sectionTriangles"]["mat_0244"]==old["triangles"]
        rows[name]=row
    (out/"manifest.json").write_text(json.dumps({"parts":rows},indent=2),encoding="utf8")


if __name__=="__main__":
    main()
